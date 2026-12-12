import CoreImage
import ImageIO
import Metal
import UIKit

/// Encodes camera frames off the ARSession delegate queue.
final class FrameImageEncoder {
    private let queue = DispatchQueue(label: "com.niwface.frame-image-encoder", qos: .userInitiated)
    private let context: CIContext = {
        if let device = MTLCreateSystemDefaultDevice() {
            return CIContext(mtlDevice: device)
        }
        return CIContext(options: [.useSoftwareRenderer: false])
    }()
    private let stateLock = NSLock()
    private var isEncoding = false

    /// Returns false and drops the frame while a previous frame is being encoded.
    @discardableResult
    func encode(pixelBuffer: CVPixelBuffer, completion: @escaping (String?) -> Void) -> Bool {
        stateLock.lock()
        guard !isEncoding else {
            stateLock.unlock()
            return false
        }
        isEncoding = true
        stateLock.unlock()

        queue.async { [context, stateLock] in
            defer {
                stateLock.lock()
                self.isEncoding = false
                stateLock.unlock()
            }

            let portraitImage = CIImage(cvPixelBuffer: pixelBuffer).oriented(forExifOrientation: 6)
            let extent = portraitImage.extent
            let side = min(extent.width, extent.height)
            guard side > 0 else {
                completion(nil)
                return
            }

            let crop = CGRect(
                x: extent.midX - side / 2,
                y: extent.midY - side / 2,
                width: side,
                height: side
            )
            let square = portraitImage
                .cropped(to: crop)
                .transformed(by: CGAffineTransform(translationX: -crop.minX, y: -crop.minY))
                .transformed(by: CGAffineTransform(scaleX: 224 / side, y: 224 / side))
            let outputRect = CGRect(x: 0, y: 0, width: 224, height: 224)
            guard let cgImage = context.createCGImage(square, from: outputRect) else {
                completion(nil)
                return
            }

            let jpegData = NSMutableData()
            guard let destination = CGImageDestinationCreateWithData(
                jpegData,
                "public.jpeg" as CFString,
                1,
                nil
            ) else {
                completion(nil)
                return
            }
            CGImageDestinationAddImage(destination, cgImage, [kCGImageDestinationLossyCompressionQuality: 0.75] as CFDictionary)
            guard CGImageDestinationFinalize(destination) else {
                completion(nil)
                return
            }

            completion((jpegData as Data).base64EncodedString())
        }
        return true
    }
}
