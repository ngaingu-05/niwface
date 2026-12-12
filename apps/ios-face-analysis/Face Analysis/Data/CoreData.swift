//
//  CoreData.swift
//  Nerve-ous
//
//  Created by Céline Aldenhoven on 28.08.22.
//

import Foundation
import CoreData

class CoreData: NSObject {
    // Singletons
    static let stack = CoreData()
    
    // MARK: - Core Data stack
    public lazy var persistentContainer: NSPersistentContainer = {
        let container = NSPersistentContainer(name: "Nerveous")
        container.loadPersistentStores(completionHandler: { (storeDescription, error) in
            if let error = error as NSError? {
                fatalError("Unresolved error \(error), \(error.userInfo)")
            }
        })
        return container
    }()
    
    public var context: NSManagedObjectContext {
            return self.persistentContainer.viewContext
    }
    
    // MARK: - Core Data Saving support
    
    func saveContext() {
        let context = persistentContainer.viewContext
        if context.hasChanges {
            do {
                try context.save()
            } catch {
                let nserror = error as NSError
                fatalError("Unresolved error \(nserror), \(nserror.userInfo)")
            }
        }
    }

    func saveContextAsynchronously() {
        let context = persistentContainer.viewContext
        context.perform {
            guard context.hasChanges else { return }
            do {
                try context.save()
            } catch {
                print("Unable to save Core Data context: \(error.localizedDescription)")
            }
        }
    }
    
    // MARK: Retrieve data
    func getRecordingsFromStorage(predicate: NSPredicate?, completion: @escaping (Result<[DataRecording], Error>) -> Void) {
        let request = NSFetchRequest<DataRecording>(entityName: "DataRecording")
        request.predicate = predicate

        let context = persistentContainer.viewContext
        context.perform {
            do {
                completion(.success(try context.fetch(request)))
            } catch {
                print("Error fetching results: \(error.localizedDescription)")
                completion(.failure(error))
            }
        }
    }
}
