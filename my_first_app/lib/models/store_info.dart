class StoreInfo {
  final String shopName;
  final String addressLine1;
  final String addressLine2;
  final String city;
  final String state;
  final String zipCode;

  const StoreInfo({
    this.shopName = '',
    this.addressLine1 = '',
    this.addressLine2 = '',
    this.city = '',
    this.state = '',
    this.zipCode = '',
  });

  StoreInfo copyWith({
    String? shopName,
    String? addressLine1,
    String? addressLine2,
    String? city,
    String? state,
    String? zipCode,
  }) {
    return StoreInfo(
      shopName: shopName ?? this.shopName,
      addressLine1: addressLine1 ?? this.addressLine1,
      addressLine2: addressLine2 ?? this.addressLine2,
      city: city ?? this.city,
      state: state ?? this.state,
      zipCode: zipCode ?? this.zipCode,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is StoreInfo &&
          runtimeType == other.runtimeType &&
          shopName == other.shopName &&
          addressLine1 == other.addressLine1 &&
          addressLine2 == other.addressLine2 &&
          city == other.city &&
          state == other.state &&
          zipCode == other.zipCode;

  @override
  int get hashCode =>
      shopName.hashCode ^
      addressLine1.hashCode ^
      addressLine2.hashCode ^
      city.hashCode ^
      state.hashCode ^
      zipCode.hashCode;

  @override
  String toString() {
    return 'StoreInfo{shopName: $shopName, addressLine1: $addressLine1, '
        'addressLine2: $addressLine2, city: $city, state: $state, zipCode: $zipCode}';
  }
}