// Drives the real Mixpanel Swift SDK (6.8.0) through a JSON list of operations and records
// every HTTP request the SDK sends. Requests are intercepted with a URLProtocol registered on
// URLSession.shared, which is the session the SDK's Network layer uses.
//
// Usage: MixpanelHarness <cases.json> <raw-output.json>

import Foundation
@testable import Mixpanel

let mockHost = "mock.mixpanel.test"
let backupHost = "backup.mixpanel.test"

final class CaptureProtocol: URLProtocol {
    static let lock = NSLock()
    static var captured: [[String: Any]] = []
    /// The server's scripted responses for the current case, consumed one per request (primary
    /// and backup requests alike). Once exhausted, every request gets 200 "1".
    static var responses: [[String: Any]] = []

    static func nextResponse() -> [String: Any] {
        lock.lock()
        defer { lock.unlock() }
        return responses.isEmpty ? ["status": 200, "body": "1"] : responses.removeFirst()
    }

    static var count: Int {
        lock.lock()
        defer { lock.unlock() }
        return captured.count
    }

    static func drain() -> [[String: Any]] {
        lock.lock()
        defer { lock.unlock() }
        let out = captured
        captured = []
        return out
    }

    override class func canInit(with request: URLRequest) -> Bool {
        return request.url?.host == mockHost || request.url?.host == backupHost
    }

    override class func canonicalRequest(for request: URLRequest) -> URLRequest {
        return request
    }

    override func startLoading() {
        let url = request.url!
        var body = request.httpBody
        if body == nil, let stream = request.httpBodyStream {
            body = readStream(stream)
        }
        let components = URLComponents(url: url, resolvingAgainstBaseURL: false)
        var entry: [String: Any] = [
            "method": request.httpMethod ?? "",
            "host": url.host ?? "",
            "path": components?.percentEncodedPath ?? url.path,
            "query": components?.percentEncodedQuery ?? "",
            "headers": request.allHTTPHeaderFields ?? [:],
        ]
        if let body = body {
            entry["body"] = String(decoding: body, as: UTF8.self)
        }
        CaptureProtocol.lock.lock()
        CaptureProtocol.captured.append(entry)
        CaptureProtocol.lock.unlock()

        let scripted = CaptureProtocol.nextResponse()
        if scripted["error"] != nil {
            client?.urlProtocol(self, didFailWithError: URLError(.notConnectedToInternet))
            return
        }
        var headers = ["Content-Type": "text/plain"]
        if let retryAfter = scripted["retryAfter"] as? String {
            headers["Retry-After"] = retryAfter
        }
        let response = HTTPURLResponse(
            url: url, statusCode: scripted["status"] as! Int, httpVersion: "HTTP/1.1",
            headerFields: headers)!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data((scripted["body"] as? String ?? "").utf8))
        client?.urlProtocolDidFinishLoading(self)
    }

    override func stopLoading() {}

    private func readStream(_ stream: InputStream) -> Data {
        stream.open()
        defer { stream.close() }
        var data = Data()
        var buffer = [UInt8](repeating: 0, count: 16384)
        while stream.hasBytesAvailable {
            let n = stream.read(&buffer, maxLength: buffer.count)
            if n <= 0 { break }
            data.append(buffer, count: n)
        }
        return data
    }
}

/// Converts JSONSerialization output into the Swift value types the SDK accepts as MixpanelType.
func toMixpanelType(_ value: Any) -> MixpanelType {
    switch value {
        case let n as NSNumber:
            if CFGetTypeID(n) == CFBooleanGetTypeID() {
                return n.boolValue
            }
            let integerTypes: Set<String> = ["c", "s", "i", "l", "q", "C", "S", "I", "L", "Q"]
            if integerTypes.contains(String(cString: n.objCType)) {
                return n.intValue
            }
            return n.doubleValue
        case let s as String:
            return s
        case is NSNull:
            return NSNull()
        case let a as [Any]:
            return a.map(toMixpanelType)
        case let d as [String: Any]:
            return d.mapValues(toMixpanelType)
        default:
            fatalError("unsupported JSON value \(value)")
    }
}

func toProperties(_ value: Any?) -> Properties? {
    guard let dict = value as? [String: Any] else { return nil }
    return dict.mapValues(toMixpanelType)
}

/// Waits until the operation just issued, and any flush it started, has fully finished. The SDK
/// does its work on `trackingQueue` and sends each batch synchronously on `networkQueue`, hopping
/// back to `trackingQueue` between batches, so alternately draining both queues until no new
/// request appears for several rounds reaches a quiescent state.
func settle(_ mp: MixpanelInstance) {
    var stableRounds = 0
    var last = -1
    while stableRounds < 4 {
        mp.trackingQueue.sync {}
        mp.networkQueue.sync {}
        let current = CaptureProtocol.count
        if current == last {
            stableRounds += 1
        } else {
            stableRounds = 0
            last = current
        }
    }
}

func run(caseObject: [String: Any], runId: String) -> [String: Any] {
    let caseId = caseObject["id"] as! String
    let operations = caseObject["operations"] as! [[String: Any]]
    let instanceName = "mpharness-\(runId)-\(caseId)"

    let config = caseObject["config"] as? [String: Any] ?? [:]
    let options = MixpanelOptions(
        token: "TEST_TOKEN",
        flushInterval: 0,
        instanceName: instanceName,
        trackAutomaticEvents: false,
        serverURL: "https://\(mockHost)",
        useGzipCompression: false)

    func launch() -> MixpanelInstance {
        let instance = Mixpanel.initialize(options: options)
        if let host = config["backupHost"] as? String {
            instance.backupHost = host
        }
        settle(instance)
        return instance
    }

    var mp = launch()
    _ = CaptureProtocol.drain()
    CaptureProtocol.lock.lock()
    CaptureProtocol.responses = caseObject["responses"] as? [[String: Any]] ?? []
    CaptureProtocol.lock.unlock()

    for op in operations {
        let name = op["op"] as! String
        switch name {
            case "track":
                mp.track(event: op["event"] as? String, properties: toProperties(op["properties"]))
            case "identify":
                mp.identify(distinctId: op["distinctId"] as! String)
            case "reset":
                mp.reset()
            case "registerSuperProperties":
                mp.registerSuperProperties(toProperties(op["properties"])!)
            case "registerSuperPropertiesOnce":
                let defaultValue = op.keys.contains("defaultValue")
                    ? toMixpanelType(op["defaultValue"]!) : nil
                mp.registerSuperPropertiesOnce(
                    toProperties(op["properties"])!, defaultValue: defaultValue)
            case "people.set":
                mp.people.set(properties: toProperties(op["properties"])!)
            case "people.increment":
                let amount = (op["amount"] as! NSNumber).doubleValue
                mp.people.increment(property: op["property"] as! String, by: amount)
            case "flush":
                mp.flush()
            case "optOutTracking":
                mp.optOutTracking()
            case "optInTracking":
                mp.optInTracking(
                    distinctId: op["distinctId"] as? String, properties: toProperties(op["properties"]))
            case "restart":
                // An app relaunch: drop the instance and create a new one with the same name, which
                // reloads identity, super properties, opt-out status, and queued records from disk.
                Mixpanel.removeInstance(name: instanceName)
                mp = launch()
            default:
                fatalError("unknown op \(name)")
        }
        settle(mp)
    }

    let requests = CaptureProtocol.drain().map { entry -> [String: Any] in
        var e = entry
        if let body = entry["body"] as? String,
            let parsed = try? JSONSerialization.jsonObject(with: Data(body.utf8), options: [.fragmentsAllowed])
        {
            e["body"] = parsed
        }
        return e
    }

    Mixpanel.removeInstance(name: instanceName)
    MixpanelPersistence.deleteMPUserDefaultsData(instanceName: instanceName)
    return ["id": caseId, "requests": requests]
}

let args = CommandLine.arguments
guard args.count == 3 else {
    FileHandle.standardError.write(Data("usage: MixpanelHarness <cases.json> <raw-output.json>\n".utf8))
    exit(2)
}
URLProtocol.registerClass(CaptureProtocol.self)

let input = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: args[1])))
let cases = (input as! [String: Any])["cases"] as! [[String: Any]]
let runId = String(UUID().uuidString.prefix(8)).lowercased()

var results: [[String: Any]] = []
for (i, c) in cases.enumerated() {
    results.append(run(caseObject: c, runId: runId))
    if (i + 1) % 25 == 0 {
        FileHandle.standardError.write(Data("ran \(i + 1)/\(cases.count) cases\n".utf8))
    }
}

let caches = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).last!
if let files = try? FileManager.default.contentsOfDirectory(atPath: caches.path) {
    for f in files where f.hasPrefix("mpharness-\(runId)-") {
        try? FileManager.default.removeItem(at: caches.appendingPathComponent(f))
    }
}

let output: [String: Any] = [
    "sdk": "mixpanel-swift 6.8.0 (3ca6df40d42864843c02f218d378c2bfb8111407)",
    "results": results,
]
let data = try JSONSerialization.data(withJSONObject: output, options: [.prettyPrinted, .sortedKeys])
try data.write(to: URL(fileURLWithPath: args[2]))
FileHandle.standardError.write(Data("wrote \(results.count) results to \(args[2])\n".utf8))
