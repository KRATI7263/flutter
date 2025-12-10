// models/wholesaler_order.dart
class WholesalerOrder {
  final int id;
  final String customer;
  final String status;
  final double? total;
  WholesalerOrder({required this.id, required this.customer, required this.status, this.total});
  factory WholesalerOrder.fromJson(Map<String, dynamic> json) => WholesalerOrder(
    id: json['id'], customer: json['customer_name'] ?? 'Unknown', status: json['status'] ?? 'PENDING', total: json['total_amount']?.toDouble(),
  );
}