import AppKit
let out = CommandLine.arguments[1]
for code in CommandLine.arguments.dropFirst(2) {
    let s = String(String.UnicodeScalarView(code.unicodeScalars.map { UnicodeScalar(127397 + $0.value)! }))
    let a = NSAttributedString(string: s, attributes: [.font: NSFont(name: "Apple Color Emoji", size: 120)!])
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 170, pixelsHigh: 170, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    a.draw(at: NSPoint(x: 5, y: 10))
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(out)/\(code).png"))
}
