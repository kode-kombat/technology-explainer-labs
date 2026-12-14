// Original offline CoreImage/Vision QR experiment. macOS + Swift only.
import Foundation
import CoreImage
import Vision
import ImageIO
import UniformTypeIdentifiers
let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
let original = "GROCERY LIST: apples, bread, milk; apples, bread, milk."
let changed = "GROCERY LIST: apples, bread, tea; apples, bread, tea."
let scale = 16, border = 4
var rows: [[String: Any]] = []
for level in ["L", "M", "Q", "H"] {
 for variant in ["control", "middle", "corner", "opposite-corner", "rotated", "changed-payload"] {
  let message = variant == "changed-payload" ? changed : original
  let filter = CIFilter(name: "CIQRCodeGenerator")!
  filter.setValue(Data(message.utf8), forKey: "inputMessage")
  filter.setValue(level, forKey: "inputCorrectionLevel")
  let image = filter.outputImage!
  let native = CIContext().createCGImage(image, from: image.extent)!
  let n = native.width, side = (n + border * 2) * scale
  let ctx = CGContext(data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: side*4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  ctx.setFillColor(CGColor(gray: 1, alpha: 1)); ctx.fill(CGRect(x:0,y:0,width:side,height:side))
  ctx.interpolationQuality = .none
  if variant == "rotated" { ctx.translateBy(x: CGFloat(side), y: 0); ctx.rotate(by: .pi / 2) }
  ctx.draw(native, in: CGRect(x:border*scale,y:border*scale,width:n*scale,height:n*scale))
  let length = ["middle", "corner", "opposite-corner"].contains(variant) ? 9 : 0
  let x = variant == "middle" ? n/2-4 : variant == "opposite-corner" ? n-10 : 1
  let y = x
  if length > 0 {ctx.setFillColor(CGColor(gray:1,alpha:1));ctx.fill(CGRect(x:(border+x)*scale,y:(border+y)*scale,width:length*scale,height:length*scale))}
  let raster = ctx.makeImage()!
  let name = level + "-" + variant
  let file = folder.appendingPathComponent(name+".png")
  let dest = CGImageDestinationCreateWithURL(file as CFURL,UTType.png.identifier as CFString,1,nil)!
  CGImageDestinationAddImage(dest,raster,nil);guard CGImageDestinationFinalize(dest) else {fatalError("PNG save failed")}
  let request = VNDetectBarcodesRequest(); request.symbologies = [.qr]
  try VNImageRequestHandler(cgImage:raster).perform([request])
  let decoded = (request.results ?? []).compactMap{$0.payloadStringValue}
  rows.append(["name":name,"level":level,"variant":variant,"payload":message,"payload_utf8_bytes":message.utf8.count,"native_extent_units":n,"image_side_pixels":side,"rotation_degrees":variant == "rotated" ? 90 : 0,"patch_native_origin_bottom_left":[x,y],"white_cover_cells":length*length,"decoded":decoded,"exact_payload_recovered":decoded.contains(message)])
 }
}
let result: [String: Any] = ["platform":ProcessInfo.processInfo.operatingSystemVersionString,"generator":"Apple CoreImage CIQRCodeGenerator","decoder":"Apple Vision VNDetectBarcodesRequest QR","integer_scale":scale,"additional_white_border_modules":border,"results":rows,"limits":"Original digital-image experiment, two plaintext payloads, four correction levels and one decoder. Masks use fixed native coordinates and equal area, not equal corrupted codewords. Rotated controls have no cover. Changing level may change symbol size and mask. No physical camera, printing, network, damage guarantee or causal internal decoder-stage diagnosis." ]
try JSONSerialization.data(withJSONObject: result,options:[.prettyPrinted,.sortedKeys]).write(to:folder.appendingPathComponent("native-results.json"))
print("Wrote 24 owned fixtures and actual decoder observations.")
