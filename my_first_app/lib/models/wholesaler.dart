class Wholesaler {
  final int id;
  final String businessName;
  final String shopName;
  final String email;
  final String name;
  final String phone;
  final String status;
  final String? description;
  final int? productCount;
  final String? profileImage;
  final String? city;
  final String? state;

  Wholesaler({
    required this.id,
    required this.name,
    required this.businessName,
    required this.shopName,
    required this.email,
    this.description,
    this.productCount,
    required this.phone,
    this.profileImage,
    this.city,
    this.state,
    required this.status,
  });

  factory Wholesaler.fromJson(Map<String, dynamic> json) {
    return Wholesaler(
      id: json['id'] ?? 0,
      businessName: json['business_name'] ?? json['shop_name'] ?? '',
      shopName: json['shop_name'] ?? '',
      email: json['email'] ?? '',
      phone: json['phone'] ?? '',
      name: json['name'] ?? 'Unknown',
      description: json['description'],
      productCount: json['product_count'],
      profileImage: json['profile_image'],
      city: json['city'],
      state: json['state'],
      status: json['status'] ?? 'PENDING',
    );
  }
}
class PaginationInfo {
  final int total;
  final int page;
  final int limit;
  final int totalPages;

  PaginationInfo({
    required this.total,
    required this.page,
    required this.limit,
    required this.totalPages,
  });

  factory PaginationInfo.fromJson(Map<String, dynamic> json) {
    return PaginationInfo(
      total: json['total'] ?? 0,
      page: json['page'] ?? 1,
      limit: json['limit'] ?? 10,
      totalPages: json['totalPages'] ?? 1,
    );
  }
}

class PaginatedWholesalerResponse {
  final bool success;
  final List<Wholesaler> data;
  final PaginationInfo pagination;

  PaginatedWholesalerResponse({
    required this.success,
    required this.data,
    required this.pagination,
  });

  factory PaginatedWholesalerResponse.fromJson(Map<String, dynamic> json) {
    return PaginatedWholesalerResponse(
      success: json['success'] == true,
      data: (json['data'] as List)
          .map((item) => Wholesaler.fromJson(item))
          .toList(),
      pagination: PaginationInfo.fromJson(json['pagination'] ?? {}),
    );
  }
}