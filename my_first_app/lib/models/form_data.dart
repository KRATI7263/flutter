import 'store_info.dart';
import 'contact_person_details.dart';
import 'business_product.dart';

class FormData {
  final StoreInfo storeInfo;
  final ContactPersonDetails contactDetails;
  final BusinessProduct businessProduct;
  final String gstNumber;
  final String panNumber;
  final bool hasAgreedToTerms;

  const FormData({
    this.storeInfo = const StoreInfo(),
    this.contactDetails = const ContactPersonDetails(),
    this.businessProduct = const BusinessProduct(),
    this.gstNumber = '',
    this.panNumber = '',
    this.hasAgreedToTerms = false,
  });

  FormData copyWith({
    StoreInfo? storeInfo,
    ContactPersonDetails? contactDetails,
    BusinessProduct? businessProduct,
    String? gstNumber,
    String? panNumber,
    bool? hasAgreedToTerms,
  }) {
    return FormData(
      storeInfo: storeInfo ?? this.storeInfo,
      contactDetails: contactDetails ?? this.contactDetails,
      businessProduct: businessProduct ?? this.businessProduct,
      gstNumber: gstNumber ?? this.gstNumber,
      panNumber: panNumber ?? this.panNumber,
      hasAgreedToTerms: hasAgreedToTerms ?? this.hasAgreedToTerms,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is FormData &&
          runtimeType == other.runtimeType &&
          storeInfo == other.storeInfo &&
          contactDetails == other.contactDetails &&
          businessProduct == other.businessProduct &&
          gstNumber == other.gstNumber &&
          panNumber == other.panNumber &&
          hasAgreedToTerms == other.hasAgreedToTerms;

  @override
  int get hashCode =>
      storeInfo.hashCode ^
      contactDetails.hashCode ^
      businessProduct.hashCode ^
      gstNumber.hashCode ^
      panNumber.hashCode ^
      hasAgreedToTerms.hashCode;

  @override
  String toString() {
    return 'FormData{storeInfo: $storeInfo, contactDetails: $contactDetails, '
        'businessProduct: $businessProduct, gstNumber: $gstNumber, '
        'panNumber: $panNumber, hasAgreedToTerms: $hasAgreedToTerms}';
  }
}