class ContactPersonDetails {
  final String fullName;
  final String email;
  final String phone;
  final String password;
  final String confirmPassword;

  const ContactPersonDetails({
    this.fullName = '',
    this.email = '',
    this.phone = '',
    this.password = '',
    this.confirmPassword = '',
  });

  ContactPersonDetails copyWith({
    String? fullName,
    String? email,
    String? phone,
    String? password,
    String? confirmPassword,
  }) {
    return ContactPersonDetails(
      fullName: fullName ?? this.fullName,
      email: email ?? this.email,
      phone: phone ?? this.phone,
      password: password ?? this.password,
      confirmPassword: confirmPassword ?? this.confirmPassword,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is ContactPersonDetails &&
          runtimeType == other.runtimeType &&
          fullName == other.fullName &&
          email == other.email &&
          phone == other.phone &&
          password == other.password &&
          confirmPassword == other.confirmPassword;

  @override
  int get hashCode =>
      fullName.hashCode ^
      email.hashCode ^
      phone.hashCode ^
      password.hashCode ^
      confirmPassword.hashCode;

  @override
  String toString() {
    return 'ContactPersonDetails{fullName: $fullName, email: $email, '
        'phone: $phone, password: *****, confirmPassword: *****}';
  }
}