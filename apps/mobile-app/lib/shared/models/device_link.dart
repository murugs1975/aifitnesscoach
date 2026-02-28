/// Represents the link between an app user and a device user profile.
class DeviceLink {
  final int deviceUserId;
  final String deviceUserEmail;
  final String deviceUserName;
  final DateTime? linkedAt;

  const DeviceLink({
    required this.deviceUserId,
    required this.deviceUserEmail,
    required this.deviceUserName,
    this.linkedAt,
  });

  factory DeviceLink.fromJson(Map<String, dynamic> json) {
    return DeviceLink(
      deviceUserId: json['device_user_id'] as int,
      deviceUserEmail: json['device_user_email'] as String,
      deviceUserName: json['device_user_name'] as String,
      linkedAt: json['linked_at'] != null
          ? DateTime.parse(json['linked_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'device_user_id': deviceUserId,
      'device_user_email': deviceUserEmail,
      'device_user_name': deviceUserName,
      'linked_at': linkedAt?.toIso8601String(),
    };
  }
}
