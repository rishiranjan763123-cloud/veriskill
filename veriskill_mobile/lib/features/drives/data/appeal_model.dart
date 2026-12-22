class Appeal {
  const Appeal(this.driveId, this.message);
  final String driveId, message;
  Map<String, dynamic> toJson() => {'drive_id': driveId, 'message': message};
}
