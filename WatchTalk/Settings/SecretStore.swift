import Foundation
import Security

// MARK: - SecretStoring

/// Small secrets (tokens) by key, behind a protocol so tests need no
/// Keychain.
protocol SecretStoring: AnyObject {
    func secret(for key: String) -> String?
    /// Stores `value`, or deletes the secret when `value` is `nil` or empty.
    func setSecret(_ value: String?, for key: String)
}

// MARK: - KeychainSecretStore

/// Generic-password Keychain items for this app, readable after the first
/// unlock and never synced or moved to another device.
final class KeychainSecretStore: SecretStoring {
    private let service: String

    init(service: String = "WatchTalk.server") {
        self.service = service
    }

    func secret(for key: String) -> String? {
        var query = baseQuery(key)
        query[kSecReturnData as String] = true
        query[kSecMatchLimit as String] = kSecMatchLimitOne
        var result: AnyObject?
        guard SecItemCopyMatching(query as CFDictionary, &result) == errSecSuccess,
              let data = result as? Data else { return nil }
        return String(data: data, encoding: .utf8)
    }

    func setSecret(_ value: String?, for key: String) {
        guard let value, !value.isEmpty else {
            SecItemDelete(baseQuery(key) as CFDictionary)
            return
        }
        // Update in place when present: delete-then-add loses the secret
        // if the add fails.
        let attributes: [String: Any] = [
            kSecValueData as String: Data(value.utf8),
            kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
        ]
        let status = SecItemUpdate(baseQuery(key) as CFDictionary, attributes as CFDictionary)
        if status == errSecItemNotFound {
            var item = baseQuery(key)
            item.merge(attributes) { _, new in new }
            let addStatus = SecItemAdd(item as CFDictionary, nil)
            precondition(addStatus == errSecSuccess, "Keychain write failed: \(addStatus)")
        } else {
            precondition(status == errSecSuccess, "Keychain update failed: \(status)")
        }
    }

    private func baseQuery(_ key: String) -> [String: Any] {
        [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: key,
        ]
    }
}
