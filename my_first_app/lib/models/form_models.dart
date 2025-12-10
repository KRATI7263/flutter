// lib/models/form_models.dart
import 'dart:io'; // ADD THIS LINE

class CompanyInfo {
  final String businessName;
  final String businessType;
  final String addressLine1;
  final String addressLine2;
  final String city;
  final String state;
  final String pincode;

  const CompanyInfo({
    this.businessName = '',
    this.businessType = '',
    this.addressLine1 = '',
    this.addressLine2 = '',
    this.city = '',
    this.state = '',
    this.pincode = '',
  });

  CompanyInfo copyWith({
    String? businessName,
    String? businessType,
    String? addressLine1,
    String? addressLine2,
    String? city,
    String? state,
    String? pincode,
  }) {
    return CompanyInfo(
      businessName: businessName ?? this.businessName,
      businessType: businessType ?? this.businessType,
      addressLine1: addressLine1 ?? this.addressLine1,
      addressLine2: addressLine2 ?? this.addressLine2,
      city: city ?? this.city,
      state: state ?? this.state,
      pincode: pincode ?? this.pincode,
    );
  }
}

class ContactDetails {
  final String fullName;
  final String email;
  final String phone;
  final String password;
  final String confirmPassword;

  const ContactDetails({
    this.fullName = '',
    this.email = '',
    this.phone = '',
    this.password = '',
    this.confirmPassword = '',
  });

  ContactDetails copyWith({
    String? fullName,
    String? email,
    String? phone,
    String? password,
    String? confirmPassword,
  }) {
    return ContactDetails(
      fullName: fullName ?? this.fullName,
      email: email ?? this.email,
      phone: phone ?? this.phone,
      password: password ?? this.password,
      confirmPassword: confirmPassword ?? this.confirmPassword,
    );
  }
}

class Verification {
  final String gstNumber;
  final String panNumber;
  final File? documentFile;
  final bool agreedToTerms;

  const Verification({
    this.gstNumber = '',
    this.panNumber = '',
    this.documentFile,
    this.agreedToTerms = false,
  });

  Verification copyWith({
    String? gstNumber,
    String? panNumber,
    File? documentFile,
    bool? agreedToTerms,
  }) {
    return Verification(
      gstNumber: gstNumber ?? this.gstNumber,
      panNumber: panNumber ?? this.panNumber,
      documentFile: documentFile ?? this.documentFile,
      agreedToTerms: agreedToTerms ?? this.agreedToTerms,
    );
  }
}

class FormData {
  final CompanyInfo companyInfo;
  final ContactDetails contactDetails;
  final Verification verification;

  const FormData({
    required this.companyInfo,
    required this.contactDetails,
    required this.verification,
  });

  FormData copyWith({
    CompanyInfo? companyInfo,
    ContactDetails? contactDetails,
    Verification? verification,
  }) {
    return FormData(
      companyInfo: companyInfo ?? this.companyInfo,
      contactDetails: contactDetails ?? this.contactDetails,
      verification: verification ?? this.verification,
    );
  }
}