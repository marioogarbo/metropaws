import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class AuthStorage {
  // encryptedSharedPreferences requires API 23+; Keystore-backed AES works from API 18
  //
  // iOS needs its own options — without iOptions the plugin falls back to
  // `unlocked` accessibility and Keychain defaults, which are wrong for a
  // bearer token in two ways:
  //
  // 1. `first_unlock_this_device` (kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly)
  //    keeps the token readable once the member has unlocked the phone after a
  //    reboot, while the `_this_device` half stops it being carried into an
  //    encrypted backup and restored onto a DIFFERENT iPhone. A JWT is a
  //    credential; it should not survive a device migration. The member simply
  //    logs in again on the new phone.
  // 2. `synchronizable: false` is the plugin default, but it is stated here on
  //    purpose: flipping it would push the token through iCloud Keychain to
  //    every device on the Apple ID.
  //
  // Note the platform difference this does NOT fix: iOS Keychain items outlive
  // app deletion, so deleting and reinstalling leaves the old token in place
  // (Android's Keystore data goes with the uninstall). That is self-healing for
  // members — AuthBloc._onCheck validates the token against /members/me and
  // clears it on 401/403/404 — but that validation only runs for role
  // 'member', so an admin or clinic reinstall can come back on a stale session.
  static const _storage = FlutterSecureStorage(
    aOptions: AndroidOptions(encryptedSharedPreferences: false),
    iOptions: IOSOptions(
      accessibility: KeychainAccessibility.first_unlock_this_device,
      synchronizable: false,
    ),
  );
  static const _keyToken = 'mp_token';
  static const _keyRole = 'mp_role';
  static const _keyMemberId = 'mp_member_id';
  static const _keyUserId = 'mp_user_id';

  static Future<void> save({
    required String token,
    required String role,
    String? memberId,
    required String userId,
  }) async {
    await Future.wait([
      _storage.write(key: _keyToken, value: token),
      _storage.write(key: _keyRole, value: role),
      _storage.write(key: _keyUserId, value: userId),
      if (memberId != null) _storage.write(key: _keyMemberId, value: memberId),
    ]);
  }

  static Future<String?> getToken() => _storage.read(key: _keyToken);
  static Future<String?> getRole() => _storage.read(key: _keyRole);
  static Future<String?> getMemberId() => _storage.read(key: _keyMemberId);
  static Future<String?> getUserId() => _storage.read(key: _keyUserId);

  static Future<void> clear() async {
    await Future.wait([
      _storage.delete(key: _keyToken),
      _storage.delete(key: _keyRole),
      _storage.delete(key: _keyMemberId),
      _storage.delete(key: _keyUserId),
    ]);
  }
}
