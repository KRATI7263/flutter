import 'package:collection/collection.dart';

class BusinessProduct {
  final String businessType;
  final List<String> productCategories;

  const BusinessProduct({
    this.businessType = '',
    this.productCategories = const [],
  });

  BusinessProduct copyWith({
    String? businessType,
    List<String>? productCategories,
  }) {
    return BusinessProduct(
      businessType: businessType ?? this.businessType,
      productCategories: productCategories ?? this.productCategories,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is BusinessProduct &&
          runtimeType == other.runtimeType &&
          businessType == other.businessType &&
          const DeepCollectionEquality()
              .equals(productCategories, other.productCategories);

  @override
  int get hashCode =>
      businessType.hashCode ^
      const DeepCollectionEquality().hash(productCategories);

  @override
  String toString() {
    return 'BusinessProduct{businessType: $businessType, '
        'productCategories: $productCategories}';
  }
}