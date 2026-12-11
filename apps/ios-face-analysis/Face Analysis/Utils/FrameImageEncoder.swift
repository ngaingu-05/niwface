import CoreImage
import CoreImage.CIFilterBuiltins
import ImageIO
import UIKit

/// Encodes ARKit camera frames away from the ARSession delegate thread.
final class FrameImageEncoder {
    private let queue = DispatchQueue(label: "com.niwface.frame-image-encoder", qos: .userInitiated)
    private let context = CIContext(options: [.useSoftwareRenderer: false])
    private let stateLock = NSLock()
    private var encoding = false

    /// Returns false when an earlier frame is still being encoded.
    @discardableResult
    func encode(pixelBuffer: CVPixelBuffer, timestamp: TimeInterval,
                completion: @escaping (TimeInterval, String?) -> Void) -> Bool {
        stateLock.lock()
        guard !encoding else {
            stateLock.unlock()
            return false
        }
        encoding = true
        stateLock.unlock()

        queue.async { [context, stateLock] in
            defer {
                stateLock.lock()
                self.encoding = false
                stateLock.unlock()
            }
            let image = CIImage(cvPixelBuffer: pixelBuffer)
                .oriented(forExifOrientation: 6)
            let extent = image.extent
            let side = min(extent.width, extent.height)
            let crop = image.cropped(to: CGRect(
                x: extent.midX - side / 2,
                y: extent.midY - side / 2,
                width: side,
                height: side
            ))
            let scaled = crop.transformed(by: CGAffineTransform(scaleX: 224 / side, y: 224 / side))
            guard let jpeg = context.jpegRepresentation(of: scaled, colorSpace: CGColorSpaceCreateDeviceRGB(), options: [:]) else {
                completion(timestamp, nil)
                return
            }
            completion(timestamp, jpeg.base64EncodedString())
        }
        return true
    }
}
