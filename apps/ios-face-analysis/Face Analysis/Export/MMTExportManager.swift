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
            let filename = ExportManager.getDocumentsDirectory().appendingPathComponent(SessionManager.sharedManager.subjectID + "_" + SessionManager.sharedManager.currentRecording.description + "_" + SessionManager.sharedManager.currentSession.uuidString + ".csv")

            CoreData.stack.getRecordingsFromStorage(predicate: sessionKeyPredicate) { result in
                switch result {
                case .failure(let error):
                    print("Could not fetch recordings for export: \(error.localizedDescription)")
                    if let completion = completion {
                        DispatchQueue.main.async {
                            completion(false)
                        }
                    }
                case .success(let recordings):
                    let exportString = ExportManager.generateCSVFormatForDataRecording(data: recordings)
                    DispatchQueue.global(qos: .background).async {
                        do {
                            try exportString.write(to: filename, atomically: true, encoding: .utf8)

                            if let completion = completion {
                                DispatchQueue.main.async {
                                    completion(true)
                                }
                            }
                        } catch {
                            print("Could not write recordings export: \(error.localizedDescription)")
                            if let completion = completion {
                                DispatchQueue.main.async {
                                    completion(false)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    func exportAllRecordings(with completion: ((_: Bool) -> Void)?) {
        DispatchQueue.global(qos: .background).async {
            // First, get all data from the database.
            let filename = ExportManager.getDocumentsDirectory().appendingPathComponent("FullExport_" + String(Date().timeIntervalSince1970) + "_BlendShapeLocations.csv")

            CoreData.stack.getRecordingsFromStorage(predicate: nil) { result in
                switch result {
                case .failure(let error):
                    print("Could not fetch recordings for export: \(error.localizedDescription)")
                    if let completion = completion {
                        DispatchQueue.main.async {
                            completion(false)
                        }
                    }
                case .success(let recordings):
                    let exportString = ExportManager.generateCSVFormatForDataRecording(data: recordings)
                    DispatchQueue.global(qos: .background).async {
                        do {
                            try exportString.write(to: filename, atomically: true, encoding: .utf8)

                            if let completion = completion {
                                DispatchQueue.main.async {
                                    completion(true)
                                }
                            }
                        } catch {
                            print("Could not write recordings export: \(error.localizedDescription)")
                            if let completion = completion {
                                DispatchQueue.main.async {
                                    completion(false)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    
    static func generateCSVFormatForDataRecording(data: [DataRecording]) -> String {
        var csvString = "uuid,session,subject,timestamp,expression,browDownLeft,browDownRight,browInnerUp,browOuterUpLeft,browOuterUpRight,eyeBlinkLeft,eyeBlinkRight,eyeLookDownLeft,eyeLookDownRight,eyeLookInLeft,eyeLookInRight,eyeLookOutLeft,eyeLookOutRight,eyeLookUpLeft,eyeLookUpRight,eyeSquintLeft,eyeSquintRight,eyeWideLeft,eyeWideRight,noseSneerLeft,noseSneerRight\n"
        
        for record in data {
            let columns: [String] = [
                csvField(record.uuid?.uuidString ?? ""),
                csvField(record.sessionId?.uuidString ?? ""),
                csvField(record.subjectName ?? ""),
                csvField(record.timestamp.map { String($0.timeIntervalSince1970) } ?? ""),
                csvField(record.expression ?? ""),
                csvField(String(record.browDownLeft)),
                csvField(String(record.browDownRight)),
                csvField(String(record.browInnerUp)),
                csvField(String(record.browOuterUpLeft)),
                csvField(String(record.browOuterUpRight)),
                csvField(String(record.eyeBlinkLeft)),
                csvField(String(record.eyeBlinkRight)),
                csvField(String(record.eyeLookDownLeft)),
                csvField(String(record.eyeLookDownRight)),
                csvField(String(record.eyeLookInLeft)),
                csvField(String(record.eyeLookInRight)),
                csvField(String(record.eyeLookOutLeft)),
                csvField(String(record.eyeLookOutRight)),
                csvField(String(record.eyeLookUpLeft)),
                csvField(String(record.eyeLookUpRight)),
                csvField(String(record.eyeSquintLeft)),
                csvField(String(record.eyeSquintRight)),
                csvField(String(record.eyeWideLeft)),
                csvField(String(record.eyeWideRight)),
                csvField(String(record.noseSneerLeft)),
                csvField(String(record.noseSneerRight))
            ]
            csvString.append(columns.joined(separator: ",") + "\n")
        }

        return csvString
    }

    private static func csvField(_ value: String) -> String {
        let escaped = value.replacingOccurrences(of: "\"", with: "\"\"")
        if escaped.contains(",") || escaped.contains("\"") || escaped.contains("\n") || escaped.contains("\r") {
            return "\"\(escaped)\""
        }
        return escaped
    }

    static func getDocumentsDirectory() -> URL {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first
            ?? FileManager.default.temporaryDirectory
    }
}
