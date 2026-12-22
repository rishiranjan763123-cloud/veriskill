import '../data/recruiter_api.dart';

class RecruiterProvider {
  final roles = RecruiterApi.roles;
  final candidates = RecruiterApi.candidates;
}

final recruiter = RecruiterProvider();
