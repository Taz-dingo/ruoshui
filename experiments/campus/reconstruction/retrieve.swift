import Foundation
import Vision
import CryptoKit

struct Item: Codable { let path: String }
struct Hit: Codable { let path: String; let distance: Float }
struct Result: Codable { let query: String; let hits: [Hit] }
let args = CommandLine.arguments
guard args.count >= 4 else { fatalError("usage: retrieve manifest.json results.json query [query ...]") }
let fm = FileManager.default
let cache = URL(fileURLWithPath: "feature-cache", isDirectory: true)
try fm.createDirectory(at: cache, withIntermediateDirectories: true)
let items = try JSONDecoder().decode([Item].self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
guard !items.isEmpty else { fatalError("empty manifest; check source roots") }
let revision = VNGenerateImageFeaturePrintRequestRevision2
var computed = 0, reused = 0
func feature(_ path: String) throws -> VNFeaturePrintObservation {
    let url = URL(fileURLWithPath: path).standardizedFileURL.resolvingSymlinksInPath()
    let a = try fm.attributesOfItem(atPath: url.path)
    let key = "\(url.path)|\(a[.size]!)|\((a[.modificationDate] as! Date).timeIntervalSince1970)|rev\(revision)|\(ProcessInfo.processInfo.operatingSystemVersionString)"
    let hash = SHA256.hash(data: Data(key.utf8)).map { String(format:"%02x", $0) }.joined()
    let cached = cache.appendingPathComponent(hash)
    if let data = try? Data(contentsOf: cached), let o = try? NSKeyedUnarchiver.unarchivedObject(ofClass: VNFeaturePrintObservation.self, from: data) { reused += 1; return o }
    let req = VNGenerateImageFeaturePrintRequest()
    req.revision = revision
    req.imageCropAndScaleOption = .scaleFit
    let handler = VNImageRequestHandler(url: url, options: [:])
    try handler.perform([req])
    guard let o = req.results?.first as? VNFeaturePrintObservation else { throw NSError(domain:"feature",code:1) }
    let data = try NSKeyedArchiver.archivedData(withRootObject:o, requiringSecureCoding:true)
    try data.write(to:cached, options:.atomic)
    computed += 1
    return o
}
var features: [(String,VNFeaturePrintObservation)] = []
var errors: [String] = []
for item in items {
    do { features.append((item.path, try feature(item.path))) }
    catch { errors.append(item.path + ": " + String(describing:error)) }
}
guard !features.isEmpty else { fatalError("no readable indexed images") }
var results: [Result] = []
for q in args.dropFirst(3) {
    let obs = try feature(q)
    var hits: [Hit] = []
    let canonical = URL(fileURLWithPath:q).standardizedFileURL.resolvingSymlinksInPath()
    for (path, o) in features {
        if URL(fileURLWithPath:path).standardizedFileURL.resolvingSymlinksInPath() == canonical { continue }
        var dist: Float = 0
        try obs.computeDistance(&dist, to:o)
        if dist.isFinite { hits.append(Hit(path:path,distance:dist)) }
    }
    hits.sort { $0.distance == $1.distance ? $0.path < $1.path : $0.distance < $1.distance }
    results.append(Result(query:q,hits:Array(hits.prefix(20))))
}
let encoder = JSONEncoder(); encoder.outputFormatting = [.prettyPrinted,.sortedKeys]
try encoder.encode(results).write(to:URL(fileURLWithPath:args[2]),options:.atomic)
try encoder.encode(errors).write(to:URL(fileURLWithPath:args[2]+".errors.json"),options:.atomic)
print("indexed=\(features.count) failed=\(errors.count) computed=\(computed) reused=\(reused)")
