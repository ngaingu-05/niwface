//
//  MMTExportManager.swift
//  Nerve-ous
//
//  Created by Lara Marie Reimer on 02.02.23.
//

import Foundation

public class ExportManager {
    
    static public let shared = ExportManager()
    
    func exportRecordings(with completion: ((_: Bool) -> Void)?) {
        DispatchQueue.global(qos: .background).async {
            // First, get all data from the database.
            let sessionKeyPredicate = NSPredicate(format: "sessionId = %@", SessionManager.sharedManager.currentSession.uuidString)
            
            CoreData.stack.getRecordingsFromStorage(predicate: sessionKeyPredicate) { (recordings) in
                let filename = ExportManager.getDocumentsDirectory().appendingPathComponent(SessionManager.sharedManager.subjectID + "_" + SessionManager.sharedManager.currentRecording.description + "_" + SessionManager.sharedManager.currentSession.uuidString + ".csv")
                
                let exportString = ExportManager.generateCSVFormatForDataRecording(data: recordings)
                print(exportString)
                
                do {
                    try exportString.write(to: filename, atomically: true, encoding: String.Encoding.utf8)
                    
                    print(exportString)
                    
                    if let completion = completion {
                        DispatchQueue.main.async {
                            completion(true)
                        }
                    }
                    
                } catch {
                    // failed to write file – bad permissions, bad filename, missing permissions, or more likely it can't be converted to the encoding
                    if let completion = completion {
                        DispatchQueue.main.async {
                            completion(true)
                        }
                    }
                }
            }
        }
    }
    
    func exportAllRecordings(with completion: ((_: Bool) -> Void)?) {
        DispatchQueue.global(qos: .background).async {
            // First, get all data from the database.
            
            CoreData.stack.getRecordingsFromStorage(predicate: nil) { (recordings) in
                let filename = ExportManager.getDocumentsDirectory().appendingPathComponent("FullExport_" + String(Date().timeIntervalSince1970) + "_BlendShapeLocations.csv")
                
                let exportString = ExportManager.generateCSVFormatForDataRecording(data: recordings)
                
                do {
                    try exportString.write(to: filename, atomically: true, encoding: String.Encoding.utf8)
                    
                    if let completion = completion {
                        DispatchQueue.main.async {
                            completion(true)
                        }
                    }
                    
                } catch {
                    // failed to write file – bad permissions, bad filename, missing permissions, or more likely it can't be converted to the encoding
                    if let completion = completion {
                        DispatchQueue.main.async {
                            completion(true)
                        }
                    }
                }
            }
        }
    }
    
    static func generateCSVFormatForDataRecording(data: [DataRecording]) -> String {
        var csvString = "uuid,session,subject,timestamp,expression,browDownLeft,browDownRight,browInnerUp,browOuterUpLeft,browOuterUpRight,cheekPuff,cheekSquintLeft,cheekSquintRight,eyeBlinkLeft,eyeBlinkRight,eyeLookDownLeft,eyeLookDownRight,eyeLookInLeft,eyeLookInRight,eyeLookOutLeft,eyeLookOutRight,eyeLookUpLeft,eyeLookUpRight,eyeSquintLeft,eyeSquintRight,eyeWideLeft,eyeWideRight,jawForward,jawLeft,jawOpen,jawRight,mouthClose,mouthDimpleLeft,mouthDimpleRight,mouthFrownLeft,mouthFrownRight,mouthFunnel,mouthLeft,mouthLowerDownLeft,mouthLowerDownRight,mouthPressLeft,mouthPressRight,mouthPucker,mouthRight,mouthRollLower,mouthRollUpper,mouthShrugLower,mouthShrugUpper,mouthSmileLeft,mouthSmileRight,mouthStretchLeft,mouthStretchRight,mouthUpperUpLeft,mouthUpperUpRight,noseSneerLeft,noseSneerRight,tongueOut\n"
        
        for record in data {
            let columns: [Any?] = [
                record.uuid,
                record.sessionId,
                record.subjectName,
                record.timestamp?.timeIntervalSince1970,
                record.expression,
                record.browDownLeft,
                record.browDownRight,
                record.browInnerUp,
                record.browOuterUpLeft,
                record.browOuterUpRight,
                record.cheekPuff,
                record.cheekSquintLeft,
                record.cheekSquintRight,
                record.eyeBlinkLeft,
                record.eyeBlinkRight,
                record.eyeLookDownLeft,
                record.eyeLookDownRight,
                record.eyeLookInLeft,
                record.eyeLookInRight,
                record.eyeLookOutLeft,
                record.eyeLookOutRight,
                record.eyeLookUpLeft,
                record.eyeLookUpRight,
                record.eyeSquintLeft,
                record.eyeSquintRight,
                record.eyeWideLeft,
                record.eyeWideRight,
                record.jawForward,
                record.jawLeft,
                record.jawOpen,
                record.jawRight,
                record.mouthClose,
                record.mouthDimpleLeft,
                record.mouthDimpleRight,
                record.mouthFrownLeft,
                record.mouthFrownRight,
                record.mouthFunnel,
                record.mouthLeft,
                record.mouthLowerDownLeft,
                record.mouthLowerDownRight,
                record.mouthPressLeft,
                record.mouthPressRight,
                record.mouthPucker,
                record.mouthRight,
                record.mouthRollLower,
                record.mouthRollUpper,
                record.mouthShrugLower,
                record.mouthShrugUpper,
                record.mouthSmileLeft,
                record.mouthSmileRight,
                record.mouthStretchLeft,
                record.mouthStretchRight,
                record.mouthUpperUpLeft,
                record.mouthUpperUpRight,
                record.noseSneerLeft,
                record.noseSneerRight,
                record.tongueOut
            ].map { csvField($0) }
            csvString.append(columns.joined(separator: ",") + "\n")
        }
        
        return csvString
    }
    
    private static func csvField(_ value: Any?) -> String {
        guard let value else { return "" }
        let text: String
        if let string = value as? String {
            text = string
        } else if let uuid = value as? UUID {
            text = uuid.uuidString
        } else {
            text = String(describing: value)
        }

        let escaped = text.replacingOccurrences(of: "\"", with: "\"\"")
        if escaped.contains(",") || escaped.contains("\"") || escaped.contains("\n") || escaped.contains("\r") {
            return "\"\(escaped)\""
        }
        return escaped
    }

    static func getDocumentsDirectory() -> URL {
        let paths = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)
        return paths[0]
    }
}
