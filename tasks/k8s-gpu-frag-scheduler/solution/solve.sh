#!/bin/bash
set -euo pipefail

cat <<'EOF' > /app/pkg/simulator/plugin/custom_score.go
package plugin

import (
	"context"
	"fmt"
	"math"
	"sort"
	"strconv"
	"strings"
	"sync"

	v1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/runtime"
	resourcehelper "k8s.io/kubectl/pkg/util/resource"
	"k8s.io/kubernetes/pkg/scheduler/framework"

	simontype "github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/type"
	gpushareutils "github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/type/open-gpu-share/utils"
	"github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/utils"
)

type podClassKey struct {
	milliCpu  int64
	milliGpu  int64
	gpuNumber int
	gpuType   string
}

type onlineTargetPod struct {
	milliCpu  int64
	milliGpu  int64
	gpuNumber int
	gpuType   string
	typeMask  uint64
	prob      float64
}

type CustomScorePlugin struct {
	handle framework.Handle

	mu                sync.RWMutex
	seenPods          map[string]struct{}
	gpuPodCounts      map[podClassKey]int
	totalGpuPods      int
	constrainedPods   int
	totalGpuPodCpu    float64
	totalGpuPodUnits  float64
	modelDemand       map[string]float64
	totalModelDemand  float64
	liveModelFreeGpus map[string]float64
	liveTotalFreeGpus float64
	liveTotalFreeCpu  float64
	modelBit          map[string]uint64
	nextBit           uint

	// Cached snapshot of the online workload distribution & 1D Bellman slot-waste table
	cachedDist        []onlineTargetPod
	cachedSlotWaste   [101]float64
	cachedAtGpuPods   int
	cachedCpuPerGpu   float64
	cachedMinGpuMilli int64
}

var _ framework.ScorePlugin = &CustomScorePlugin{}
var _ framework.ScoreExtensions = &CustomScorePlugin{}

func NewCustomScorePlugin(_ runtime.Object, handle framework.Handle) (framework.Plugin, error) {
	p := &CustomScorePlugin{
		handle:            handle,
		seenPods:          make(map[string]struct{}),
		gpuPodCounts:      make(map[podClassKey]int),
		modelDemand:       make(map[string]float64),
		liveModelFreeGpus: make(map[string]float64),
		modelBit:          make(map[string]uint64),
		cachedCpuPerGpu:   12000.0,
		cachedMinGpuMilli: 100,
	}
	allocateGpuIdFunc[p.Name()] = func(nodeRes simontype.NodeResource, podRes simontype.PodResource, _ simontype.GpuPluginCfg, _ *simontype.TargetPodList) string {
		return p.selectGpuId(nodeRes, podRes)
	}
	return p, nil
}

func (p *CustomScorePlugin) Name() string {
	return simontype.CustomScorePluginName
}

func (p *CustomScorePlugin) ScoreExtensions() framework.ScoreExtensions {
	return p
}

func (p *CustomScorePlugin) NormalizeScore(ctx context.Context, state *framework.CycleState, pod *v1.Pod, scores framework.NodeScoreList) *framework.Status {
	if len(scores) == 0 {
		return framework.NewStatus(framework.Success)
	}
	var highest int64 = math.MinInt64
	var lowest int64 = math.MaxInt64
	for _, ns := range scores {
		if ns.Score > highest {
			highest = ns.Score
		}
		if ns.Score < lowest {
			lowest = ns.Score
		}
	}
	if highest == lowest {
		for i := range scores {
			scores[i].Score = framework.MaxNodeScore
		}
		return framework.NewStatus(framework.Success)
	}
	// Preserve the exact highest-scoring node at MaxNodeScore (100), scaling all others into [0, 99].
	span := float64(highest) - float64(lowest)
	for i := range scores {
		if scores[i].Score == highest {
			scores[i].Score = framework.MaxNodeScore
		} else {
			v := int64(math.Floor((float64(scores[i].Score) - float64(lowest)) * 99.0 / span))
			if v < framework.MinNodeScore {
				v = framework.MinNodeScore
			}
			if v >= framework.MaxNodeScore {
				v = framework.MaxNodeScore - 1
			}
			scores[i].Score = v
		}
	}
	return framework.NewStatus(framework.Success)
}

func (p *CustomScorePlugin) getModelBitLocked(model string) uint64 {
	if model == "" {
		return 0
	}
	if b, ok := p.modelBit[model]; ok {
		return b
	}
	if p.nextBit < 63 {
		b := uint64(1) << p.nextBit
		p.nextBit++
		p.modelBit[model] = b
		return b
	}
	return 0
}

func (p *CustomScorePlugin) getTypeMaskLocked(gpuType string) uint64 {
	if gpuType == "" {
		return 0
	}
	var mask uint64
	for _, m := range strings.Split(gpuType, "|") {
		m = strings.TrimSpace(m)
		if m != "" {
			mask |= p.getModelBitLocked(m)
		}
	}
	return mask
}

func (p *CustomScorePlugin) refreshLiveSupplyLocked() {
	if p.handle == nil {
		return
	}
	nodeInfos, err := p.handle.SnapshotSharedLister().NodeInfos().List()
	if err != nil || len(nodeInfos) == 0 {
		return
	}
	for k := range p.liveModelFreeGpus {
		delete(p.liveModelFreeGpus, k)
	}
	p.liveTotalFreeGpus = 0
	p.liveTotalFreeCpu = 0
	for _, ni := range nodeInfos {
		nr := utils.GetNodeResourceViaNodeInfo(ni)
		if nr == nil || nr.GpuNumber <= 0 {
			continue
		}
		p.getModelBitLocked(nr.GpuType)
		freeG := float64(nr.GetTotalMilliGpuLeft()) / 1000.0
		p.liveModelFreeGpus[nr.GpuType] += freeG
		p.liveTotalFreeGpus += freeG
		p.liveTotalFreeCpu += float64(nr.MilliCpuLeft)
	}
}

func (p *CustomScorePlugin) observePod(pod *v1.Pod, podRes simontype.PodResource) {
	key := utils.GeneratePodKey(pod)
	p.mu.RLock()
	_, seen := p.seenPods[key]
	p.mu.RUnlock()
	if seen {
		return
	}

	p.mu.Lock()
	defer p.mu.Unlock()
	if _, seen := p.seenPods[key]; seen {
		return
	}
	p.seenPods[key] = struct{}{}
	p.refreshLiveSupplyLocked()

	if podRes.GpuNumber <= 0 {
		return
	}

	ck := podClassKey{
		milliCpu:  podRes.MilliCpu,
		milliGpu:  podRes.MilliGpu,
		gpuNumber: podRes.GpuNumber,
		gpuType:   podRes.GpuType,
	}
	p.gpuPodCounts[ck]++
	p.totalGpuPods++

	gpuUnits := float64(podRes.TotalMilliGpu()) / 1000.0
	if gpuUnits > 0 {
		p.totalGpuPodCpu += float64(podRes.MilliCpu)
		p.totalGpuPodUnits += gpuUnits
	}

	if podRes.GpuType != "" {
		p.constrainedPods++
		models := strings.Split(podRes.GpuType, "|")
		uniq := make(map[string]struct{}, len(models))
		for _, m := range models {
			m = strings.TrimSpace(m)
			if m != "" {
				uniq[m] = struct{}{}
				p.getModelBitLocked(m)
			}
		}
		if len(uniq) > 0 {
			w := gpuUnits / float64(len(uniq))
			for m := range uniq {
				p.modelDemand[m] += w
				p.totalModelDemand += w
			}
		}
	}
}

// Generic cold-start prior (decays linearly to 0 over the first 25 observed GPU pods).
func defaultPriorDist() []onlineTargetPod {
	return []onlineTargetPod{
		{milliCpu: 6000, milliGpu: 250, gpuNumber: 1, prob: 0.18},
		{milliCpu: 8000, milliGpu: 500, gpuNumber: 1, prob: 0.22},
		{milliCpu: 12000, milliGpu: 1000, gpuNumber: 1, prob: 0.45},
		{milliCpu: 24000, milliGpu: 1000, gpuNumber: 2, prob: 0.05},
		{milliCpu: 48000, milliGpu: 1000, gpuNumber: 4, prob: 0.05},
		{milliCpu: 64000, milliGpu: 1000, gpuNumber: 8, prob: 0.05},
	}
}

// computeSlotWasteDP solves a 1D Bellman recursion for expected residual GPU-milli waste
// on a single GPU slot with remaining capacity s*10 mGPU under the online 1-GPU pod distribution.
func computeSlotWasteDP(dist []onlineTargetPod) [101]float64 {
	var pSize [101]float64
	for i := range dist {
		tp := &dist[i]
		if tp.gpuNumber != 1 || tp.milliGpu <= 0 {
			continue
		}
		b := int((tp.milliGpu + 9) / 10)
		if b < 1 {
			b = 1
		}
		if b > 100 {
			b = 100
		}
		pSize[b] += tp.prob
	}

	var W [101]float64
	W[0] = 0.0
	const horizon = 12.0
	for s := 1; s <= 100; s++ {
		var pFit, wNext, wSum float64
		for b := 1; b <= s; b++ {
			pb := pSize[b]
			if pb <= 0 {
				continue
			}
			pFit += pb
			w := pb * float64(b)
			wNext += w * W[s-b]
			wSum += w
		}
		if pFit <= 1e-9 || wSum <= 0 {
			W[s] = float64(s * 10)
		} else {
			alpha := 1.0 - math.Pow(1.0-math.Min(1.0, pFit), horizon)
			W[s] = (1.0-alpha)*float64(s*10) + alpha*(wNext/wSum)
		}
	}
	return W
}

func (p *CustomScorePlugin) getOnlineState(nodeGpuType string) ([]onlineTargetPod, [101]float64, float64, float64, int64, uint64) {
	p.mu.RLock()
	needRebuild := p.cachedDist == nil ||
		(p.totalGpuPods <= 30 && p.totalGpuPods != p.cachedAtGpuPods) ||
		(p.totalGpuPods-p.cachedAtGpuPods >= 8)
	if !needRebuild {
		dist := p.cachedDist
		slotW := p.cachedSlotWaste
		cpuPerGpu := p.cachedCpuPerGpu
		minGpu := p.cachedMinGpuMilli
		nodeMask := p.modelBit[nodeGpuType]
		constrainedFrac := 0.0
		if p.totalGpuPods > 0 {
			constrainedFrac = float64(p.constrainedPods) / float64(p.totalGpuPods)
		}
		p.mu.RUnlock()
		return dist, slotW, cpuPerGpu, constrainedFrac, minGpu, nodeMask
	}
	p.mu.RUnlock()

	p.mu.Lock()
	defer p.mu.Unlock()

	nodeMask := p.getModelBitLocked(nodeGpuType)
	stillNeed := p.cachedDist == nil ||
		(p.totalGpuPods <= 30 && p.totalGpuPods != p.cachedAtGpuPods) ||
		(p.totalGpuPods-p.cachedAtGpuPods >= 8)
	if !stillNeed {
		constrainedFrac := 0.0
		if p.totalGpuPods > 0 {
			constrainedFrac = float64(p.constrainedPods) / float64(p.totalGpuPods)
		}
		return p.cachedDist, p.cachedSlotWaste, p.cachedCpuPerGpu, constrainedFrac, p.cachedMinGpuMilli, nodeMask
	}

	prior := defaultPriorDist()
	if p.totalGpuPods == 0 {
		p.cachedDist = prior
		p.cachedSlotWaste = computeSlotWasteDP(prior)
		p.cachedAtGpuPods = 0
		p.cachedCpuPerGpu = 12000.0
		p.cachedMinGpuMilli = 100
		return p.cachedDist, p.cachedSlotWaste, p.cachedCpuPerGpu, 0.0, p.cachedMinGpuMilli, nodeMask
	}

	type kv struct {
		k podClassKey
		c int
	}
	items := make([]kv, 0, len(p.gpuPodCounts))
	for k, c := range p.gpuPodCounts {
		items = append(items, kv{k: k, c: c})
	}
	sort.Slice(items, func(i, j int) bool {
		if items[i].c != items[j].c {
			return items[i].c > items[j].c
		}
		if items[i].k.gpuNumber != items[j].k.gpuNumber {
			return items[i].k.gpuNumber < items[j].k.gpuNumber
		}
		if items[i].k.milliGpu != items[j].k.milliGpu {
			return items[i].k.milliGpu < items[j].k.milliGpu
		}
		if items[i].k.milliCpu != items[j].k.milliCpu {
			return items[i].k.milliCpu < items[j].k.milliCpu
		}
		return items[i].k.gpuType < items[j].k.gpuType
	})

	const maxClasses = 96
	targetMass := 0.95 * float64(p.totalGpuPods)
	var keptSum float64
	cutoff := 0
	var minGpu int64 = gpushareutils.MILLI
	for cutoff < len(items) && cutoff < maxClasses {
		keptSum += float64(items[cutoff].c)
		if items[cutoff].k.milliGpu > 0 && items[cutoff].k.milliGpu < minGpu {
			minGpu = items[cutoff].k.milliGpu
		}
		cutoff++
		if keptSum >= targetMass && cutoff >= 12 {
			break
		}
	}
	items = items[:cutoff]
	if minGpu > 250 {
		minGpu = 250
	}
	if minGpu < 100 {
		minGpu = 100
	}

	empWeight := math.Min(1.0, float64(p.totalGpuPods)/25.0)
	priorWeight := 1.0 - empWeight

	dist := make([]onlineTargetPod, 0, len(items)+len(prior))
	for _, it := range items {
		dist = append(dist, onlineTargetPod{
			milliCpu:  it.k.milliCpu,
			milliGpu:  it.k.milliGpu,
			gpuNumber: it.k.gpuNumber,
			gpuType:   it.k.gpuType,
			typeMask:  p.getTypeMaskLocked(it.k.gpuType),
			prob:      empWeight * float64(it.c) / keptSum,
		})
	}
	if priorWeight > 1e-6 {
		for _, pr := range prior {
			dist = append(dist, onlineTargetPod{
				milliCpu:  pr.milliCpu,
				milliGpu:  pr.milliGpu,
				gpuNumber: pr.gpuNumber,
				prob:      priorWeight * pr.prob,
			})
		}
	}

	empCpuPerGpu := 12000.0
	if p.totalGpuPodUnits > 0 {
		empCpuPerGpu = p.totalGpuPodCpu / p.totalGpuPodUnits
	}
	cpuPerGpu := empWeight*empCpuPerGpu + priorWeight*12000.0

	p.cachedDist = dist
	p.cachedSlotWaste = computeSlotWasteDP(dist)
	p.cachedAtGpuPods = p.totalGpuPods
	p.cachedCpuPerGpu = cpuPerGpu
	p.cachedMinGpuMilli = minGpu
	constrainedFrac := float64(p.constrainedPods) / float64(p.totalGpuPods)
	return p.cachedDist, p.cachedSlotWaste, cpuPerGpu, constrainedFrac, minGpu, nodeMask
}

// fastOnlineNodeFrag computes exact expected stranded GPU-milli on a node under the online pod distribution.
func fastOnlineNodeFrag(milliCpuLeft int64, gpuLeft []int64, nodeMask uint64, nodeGpuType string, dist []onlineTargetPod) float64 {
	var idleTotalInt int64
	var maxLeft int64
	var freeFull int
	for _, left := range gpuLeft {
		idleTotalInt += left
		if left > maxLeft {
			maxLeft = left
		}
		if left >= gpushareutils.MILLI {
			freeFull++
		}
	}
	if idleTotalInt <= 0 {
		return 0.0
	}
	idleTotal := float64(idleTotalInt)
	partialSum := float64(idleTotalInt - int64(freeFull)*gpushareutils.MILLI)

	var frag float64
	for i := range dist {
		tp := &dist[i]
		if tp.gpuType != "" {
			if tp.typeMask != 0 && nodeMask != 0 {
				if (tp.typeMask & nodeMask) == 0 {
					frag += tp.prob * idleTotal
					continue
				}
			} else if !utils.IsNodeAccessibleToPodByType(nodeGpuType, tp.gpuType) {
				frag += tp.prob * idleTotal
				continue
			}
		}
		if milliCpuLeft < tp.milliCpu {
			frag += tp.prob * idleTotal
			continue
		}
		if tp.gpuNumber == 1 {
			if maxLeft < tp.milliGpu {
				frag += tp.prob * idleTotal
				continue
			}
			if tp.milliGpu >= gpushareutils.MILLI {
				frag += tp.prob * partialSum
			} else {
				var localFrag int64
				for _, left := range gpuLeft {
					if left < tp.milliGpu {
						localFrag += left
					}
				}
				frag += tp.prob * float64(localFrag)
			}
		} else {
			if freeFull < tp.gpuNumber {
				frag += tp.prob * idleTotal
				continue
			}
			frag += tp.prob * partialSum
		}
	}
	return frag
}

// cpuStrandingPotential estimates structural GPU-milli at risk of CPU-induced stranding
// using a strictly convex Lyapunov potential in the CPU shortfall fraction s = max(0, 1 - C / (G_usable * rTarget)).
func cpuStrandingPotential(milliCpuLeft int64, gpuLeft []int64, cpuPerGpu float64, minUsableMilli int64) float64 {
	var usableMilli int64
	for _, left := range gpuLeft {
		if left >= minUsableMilli {
			usableMilli += left
		}
	}
	if usableMilli <= 0 {
		return 0.0
	}
	rTarget := math.Max(10500.0, cpuPerGpu*1.18)
	neededCpu := (float64(usableMilli) / 1000.0) * rTarget
	if float64(milliCpuLeft) >= neededCpu {
		return 0.0
	}
	s := 1.0 - float64(milliCpuLeft)/neededCpu
	return float64(usableMilli) * (0.65*s + 1.35*s*s)
}

func slotIdx(milli int64) int {
	if milli <= 0 {
		return 0
	}
	idx := int(milli / 10)
	if idx > 100 {
		return 100
	}
	return idx
}

func (p *CustomScorePlugin) modelScarcityPenalty(nodeRes simontype.NodeResource, podRes simontype.PodResource, constrainedFrac float64) float64 {
	if constrainedFrac < 0.02 || podRes.GpuNumber <= 0 {
		return 0.0
	}
	p.mu.RLock()
	liveFree := p.liveModelFreeGpus[nodeRes.GpuType]
	liveTotal := p.liveTotalFreeGpus
	demand := p.modelDemand[nodeRes.GpuType]
	totalDemand := p.totalModelDemand
	p.mu.RUnlock()

	if liveTotal <= 0 || totalDemand <= 0 || demand <= 0 {
		return 0.0
	}

	supplyShare := math.Max(0.004, liveFree/liveTotal)
	demandShare := demand / totalDemand
	pressure := demandShare / supplyShare

	// Only penalize genuinely scarce models (excess demand-to-supply pressure above 0.5)
	// so abundant majority models (pressure ~ 0.1-0.3) incur zero artificial penalty.
	excessPressure := math.Max(0.0, pressure-0.5)
	if excessPressure <= 0 {
		return 0.0
	}

	if podRes.GpuType == "" {
		return constrainedFrac * float64(podRes.TotalMilliGpu()) * 0.90 * math.Min(6.0, excessPressure)
	}
	if strings.Contains(podRes.GpuType, "|") {
		return constrainedFrac * float64(podRes.TotalMilliGpu()) * 0.30 * math.Min(6.0, excessPressure)
	}
	return 0.0
}

// effectiveCpuWeight gates soft CPU-ratio healing whenever:
// (a) hard GPU-model scarcity protection applies (scarcityPen > 0), or
// (b) live cluster-wide free CPU per free GPU drops into saturation.
func (p *CustomScorePlugin) effectiveCpuWeight(cpuPotDelta, scarcityPen, cpuPerGpu float64) float64 {
	const baseW = 0.55
	w := baseW

	// Gate soft negative CPU-ratio healing on scarce models so hard model scarcity always dominates,
	// while keeping positive CPU-stranding protection intact.
	if scarcityPen > 0 && cpuPotDelta < 0 {
		w *= 1.0 / (1.0 + scarcityPen/200.0)
	}

	// Attenuate under live cluster-wide CPU saturation so GPU pods pack tightly by fragDelta
	// instead of leaving spare CPU pockets on GPU nodes for CPU-only overload to claim.
	p.mu.RLock()
	freeCpu := p.liveTotalFreeCpu
	freeGpus := p.liveTotalFreeGpus
	p.mu.RUnlock()

	if freeGpus > 20.0 {
		liveCpuPerGpu := freeCpu / freeGpus
		rTarget := math.Max(10500.0, cpuPerGpu*1.18)
		if liveCpuPerGpu < rTarget {
			satScale := math.Max(0.0, (liveCpuPerGpu-0.70*rTarget)/(0.30*rTarget))
			w *= satScale
		}
	}
	return w
}

func (p *CustomScorePlugin) scoreGpuPod(nodeRes simontype.NodeResource, podRes simontype.PodResource) (float64, string) {
	dist, slotW, cpuPerGpu, constrainedFrac, minUsable, nodeMask := p.getOnlineState(nodeRes.GpuType)
	fragBefore := fastOnlineNodeFrag(nodeRes.MilliCpuLeft, nodeRes.MilliGpuLeftList, nodeMask, nodeRes.GpuType, dist)
	cpuPotBefore := cpuStrandingPotential(nodeRes.MilliCpuLeft, nodeRes.MilliGpuLeftList, cpuPerGpu, minUsable)
	scarcityPen := p.modelScarcityPenalty(nodeRes, podRes, constrainedFrac)

	var stackBuf [16]int64
	var gpuBuf []int64
	nGpu := len(nodeRes.MilliGpuLeftList)
	if nGpu <= len(stackBuf) {
		gpuBuf = stackBuf[:nGpu]
	} else {
		gpuBuf = make([]int64, nGpu)
	}
	copy(gpuBuf, nodeRes.MilliGpuLeftList)
	cpuAfter := nodeRes.MilliCpuLeft - podRes.MilliCpu

	if podRes.GpuNumber == 1 && podRes.MilliGpu < gpushareutils.MILLI {
		bestCost := math.Inf(1)
		bestLeft := int64(math.MaxInt64)
		bestGpu := ""
		var totalLeftBefore int64
		for _, v := range gpuBuf {
			totalLeftBefore += v
		}
		leftAfter := float64(totalLeftBefore - podRes.MilliGpu)

		var seenVals [16]int64
		seenN := 0
		for i, left := range gpuBuf {
			if left < podRes.MilliGpu {
				continue
			}
			dup := false
			for j := 0; j < seenN; j++ {
				if seenVals[j] == left {
					dup = true
					break
				}
			}
			if dup {
				continue
			}
			if seenN < len(seenVals) {
				seenVals[seenN] = left
				seenN++
			}

			rem := left - podRes.MilliGpu
			gpuBuf[i] = rem
			fragDelta := fastOnlineNodeFrag(cpuAfter, gpuBuf, nodeMask, nodeRes.GpuType, dist) - fragBefore
			cpuPotDelta := cpuStrandingPotential(cpuAfter, gpuBuf, cpuPerGpu, minUsable) - cpuPotBefore
			gpuBuf[i] = left

			slotWasteDelta := slotW[slotIdx(rem)] - slotW[slotIdx(left)]
			tieBreak := 0.002*float64(rem) + 0.0005*leftAfter
			wCpu := p.effectiveCpuWeight(cpuPotDelta, scarcityPen, cpuPerGpu)

			cost := fragDelta + 1.2*slotWasteDelta + wCpu*cpuPotDelta + scarcityPen + tieBreak
			if bestGpu == "" || cost < bestCost-1e-6 || (math.Abs(cost-bestCost) <= 1e-6 && left < bestLeft) {
				bestCost = cost
				bestLeft = left
				bestGpu = strconv.Itoa(i)
			}
		}
		if bestGpu == "" {
			return -1e9, ""
		}
		return -bestCost, bestGpu
	}

	rem := podRes.GpuNumber
	var leftAfterInt int64
	for i := 0; i < nGpu; i++ {
		if rem > 0 && gpuBuf[i] >= gpushareutils.MILLI {
			gpuBuf[i] -= gpushareutils.MILLI
			rem--
		}
		leftAfterInt += gpuBuf[i]
	}
	if rem > 0 {
		return -1e9, ""
	}
	fragDelta := fastOnlineNodeFrag(cpuAfter, gpuBuf, nodeMask, nodeRes.GpuType, dist) - fragBefore
	cpuPotDelta := cpuStrandingPotential(cpuAfter, gpuBuf, cpuPerGpu, minUsable) - cpuPotBefore
	tieBreak := 0.0005 * float64(leftAfterInt)
	wCpu := p.effectiveCpuWeight(cpuPotDelta, scarcityPen, cpuPerGpu)

	cost := fragDelta + wCpu*cpuPotDelta + scarcityPen + tieBreak
	return -cost, simontype.AllocateExclusiveGpuId(nodeRes, podRes)
}

// scoreCpuOnlyPod uses 3-tier concentrated placement without convex s^2 or Worst-Fit surplus spreading:
// - Tier 1: zero usable free GPUs (pack CPU tightly, zero stranding risk).
// - Tier 2: positive safe surplus CPU on non-intact/small-GPU nodes (leaves >= rTarget per usable GPU).
// - Tier 3: cluster surplus CPU exhausted — linear shortfall + intact multi-GPU node protection +
//           small-GPU concentration so unavoidable CPU-only overload stays off intact 8-GPU servers.
func (p *CustomScorePlugin) scoreCpuOnlyPod(nodeRes simontype.NodeResource, podRes simontype.PodResource) float64 {
	dist, _, cpuPerGpu, _, minUsable, nodeMask := p.getOnlineState(nodeRes.GpuType)
	freeGpuMilli := nodeRes.GetTotalMilliGpuLeft()
	cpuAfter := nodeRes.MilliCpuLeft - podRes.MilliCpu

	var usableMilli int64
	freeFull := 0
	for _, left := range nodeRes.MilliGpuLeftList {
		if left >= minUsable {
			usableMilli += left
		}
		if left >= gpushareutils.MILLI {
			freeFull++
		}
	}
	if usableMilli == 0 {
		return 1000000.0 - 0.001*float64(cpuAfter) - 0.005*float64(freeGpuMilli)
	}

	fragDelta := fastOnlineNodeFrag(cpuAfter, nodeRes.MilliGpuLeftList, nodeMask, nodeRes.GpuType, dist) -
		fastOnlineNodeFrag(nodeRes.MilliCpuLeft, nodeRes.MilliGpuLeftList, nodeMask, nodeRes.GpuType, dist)

	rTarget := math.Max(10500.0, cpuPerGpu*1.25)
	neededCpu := (float64(usableMilli) / 1000.0) * rTarget
	surplusAfter := float64(cpuAfter) - neededCpu

	intactPen := 0.0
	if nodeRes.GpuNumber >= 4 && freeFull == nodeRes.GpuNumber && nodeRes.MilliCpuLeft == nodeRes.MilliCpuCapacity {
		intactPen = 400.0 * float64(nodeRes.GpuNumber)
	}

	if surplusAfter >= 0 && intactPen == 0 {
		return 500000.0 - fragDelta - 0.06*float64(usableMilli) - 0.0005*surplusAfter
	}

	shortfallPen := 0.0
	if surplusAfter < 0 {
		shortfallPen = 1.5 * (-surplusAfter / rTarget) * 1000.0
	}
	return -(fragDelta + shortfallPen + intactPen + 0.08*float64(usableMilli))
}

func (p *CustomScorePlugin) selectGpuId(nodeRes simontype.NodeResource, podRes simontype.PodResource) string {
	if podRes.GpuNumber == 1 && podRes.MilliGpu < gpushareutils.MILLI {
		_, gpuId := p.scoreGpuPod(nodeRes, podRes)
		return gpuId
	}
	return simontype.AllocateExclusiveGpuId(nodeRes, podRes)
}

func (p *CustomScorePlugin) Score(ctx context.Context, state *framework.CycleState, pod *v1.Pod, nodeName string) (int64, *framework.Status) {
	if podReq, _ := resourcehelper.PodRequestsAndLimits(pod); len(podReq) == 0 {
		return framework.MaxNodeScore, framework.NewStatus(framework.Success)
	}

	nodeResPtr := utils.GetNodeResourceViaHandleAndName(p.handle, nodeName)
	if nodeResPtr == nil {
		return framework.MinNodeScore, framework.NewStatus(framework.Error, fmt.Sprintf("failed to get nodeRes(%s)", nodeName))
	}
	nodeRes := *nodeResPtr
	podRes := utils.GetPodResource(pod)

	if !utils.IsNodeAccessibleToPod(nodeRes, podRes) {
		return framework.MinNodeScore, framework.NewStatus(framework.Error, fmt.Sprintf("Node (%s) does not match GPU type request", nodeName))
	}

	p.observePod(pod, podRes)

	var raw float64
	if podRes.GpuNumber == 0 {
		raw = p.scoreCpuOnlyPod(nodeRes, podRes)
	} else {
		raw, _ = p.scoreGpuPod(nodeRes, podRes)
	}

	const scale = 10000.0
	scaled := int64(math.Round(raw * scale))
	return scaled, framework.NewStatus(framework.Success)
}
EOF

cd /app
go build -mod=vendor -o /app/bin/simon ./cmd
