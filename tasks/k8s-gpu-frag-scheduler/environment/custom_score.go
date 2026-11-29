package plugin

import (
	"context"
	"fmt"
	"strconv"

	v1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/runtime"
	resourcehelper "k8s.io/kubectl/pkg/util/resource"
	"k8s.io/kubernetes/pkg/scheduler/framework"

	simontype "github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/type"
	gpushareutils "github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/type/open-gpu-share/utils"
	"github.com/hkust-adsl/kubernetes-scheduler-simulator/pkg/utils"
)

// CustomScorePlugin is the Kubernetes ScorePlugin you need to implement.
//
// Starter implementation: default Kubernetes-style LeastAllocated (spreads pods
// across nodes/GPUs with the most free capacity). Replace Score() and
// allocateGpuIdBasedOnCustomScore() with your online anti-fragmentation scheduler.
type CustomScorePlugin struct {
	handle framework.Handle
}

var _ framework.ScorePlugin = &CustomScorePlugin{}

func NewCustomScorePlugin(_ runtime.Object, handle framework.Handle) (framework.Plugin, error) {
	plugin := &CustomScorePlugin{
		handle: handle,
	}
	allocateGpuIdFunc[plugin.Name()] = allocateGpuIdBasedOnCustomScore
	return plugin, nil
}

func (plugin *CustomScorePlugin) Name() string {
	return simontype.CustomScorePluginName
}

func (plugin *CustomScorePlugin) Score(ctx context.Context, state *framework.CycleState, pod *v1.Pod, nodeName string) (int64, *framework.Status) {
	if podReq, _ := resourcehelper.PodRequestsAndLimits(pod); len(podReq) == 0 {
		return framework.MaxNodeScore, framework.NewStatus(framework.Success)
	}

	nodeResPtr := utils.GetNodeResourceViaHandleAndName(plugin.handle, nodeName)
	if nodeResPtr == nil {
		return framework.MinNodeScore, framework.NewStatus(framework.Error, fmt.Sprintf("failed to get nodeRes(%s)", nodeName))
	}
	nodeRes := *nodeResPtr
	podRes := utils.GetPodResource(pod)

	if !utils.IsNodeAccessibleToPod(nodeRes, podRes) {
		return framework.MinNodeScore, framework.NewStatus(framework.Error, fmt.Sprintf("Node (%s) does not match GPU type request", nodeName))
	}

	// Starter stub: LeastAllocated (prefer nodes with the highest fraction of free GPU + CPU).
	cpuFrac := 0.0
	if nodeRes.MilliCpuCapacity > 0 {
		cpuFrac = float64(nodeRes.MilliCpuLeft) / float64(nodeRes.MilliCpuCapacity)
	}
	gpuFrac := 0.0
	if nodeRes.GpuNumber > 0 {
		gpuFrac = float64(nodeRes.GetTotalMilliGpuLeft()) / float64(nodeRes.GpuNumber*gpushareutils.MILLI)
	}
	score := int64(0.5 * (cpuFrac + gpuFrac) * float64(framework.MaxNodeScore))
	return score, framework.NewStatus(framework.Success)
}

func (plugin *CustomScorePlugin) ScoreExtensions() framework.ScoreExtensions {
	return nil
}

// allocateGpuIdBasedOnCustomScore chooses the GPU device ID(s) on the chosen node
// during the Reserve phase of Open-Gpu-Share.
// Note: typicalPods is always nil for CustomScore (online-only scheduling).
func allocateGpuIdBasedOnCustomScore(nodeRes simontype.NodeResource, podRes simontype.PodResource, _ simontype.GpuPluginCfg, _ *simontype.TargetPodList) (gpuId string) {
	if podRes.GpuNumber == 1 && podRes.MilliGpu < gpushareutils.MILLI {
		// Starter stub: worst-fit GPU (picks the GPU with the most remaining free capacity).
		bestId := -1
		var bestLeft int64 = -1
		for id, milliGpuLeft := range nodeRes.MilliGpuLeftList {
			if milliGpuLeft >= podRes.MilliGpu && milliGpuLeft > bestLeft {
				bestLeft = milliGpuLeft
				bestId = id
			}
		}
		if bestId >= 0 {
			return strconv.Itoa(bestId)
		}
		return ""
	}
	return simontype.AllocateExclusiveGpuId(nodeRes, podRes)
}
