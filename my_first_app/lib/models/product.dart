class Product {
  final int id;
  final String name;
  final String? description;
  final String? image;
  final double? price;
  final int? stock;
  final int? wholesalerId;

  Product({
    required this.id,
    required this.name,
    this.description,
    this.image,
    this.price,
    this.stock,
    this.wholesalerId,
  });

  factory Product.fromJson(Map<String, dynamic> json) {
    return Product(
      id: json['id'],
      name: json['name'] ?? '',
      description: json['description'],
      image: json['image'],
      price: json['price'] != null ? double.tryParse(json['price'].toString()) : null,
      stock: json['stock'],
      wholesalerId: json['wholesalerId'],
    );
  }
}
