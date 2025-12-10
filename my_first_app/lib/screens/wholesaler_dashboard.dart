// // lib/screens/wholesaler_dashboard.dart
// import 'package:flutter/material.dart';
// import 'package:shared_preferences/shared_preferences.dart';
// import '../services/api_service.dart';
// import '../models/wholesaler_order.dart';
// import '../widgets/wholesaler_sidebar.dart';
// import '../widgets/wholesaler_header.dart';

// class WholesalerDashboard extends StatefulWidget {
//   const WholesalerDashboard({super.key});
//   @override
//   State<WholesalerDashboard> createState() => _WholesalerDashboardState();
// }

// class _WholesalerDashboardState extends State<WholesalerDashboard> {
//   final ApiService _apiService = ApiService();

//   bool isLoading = true;
//   bool isSidebarCollapsed = false;
//   bool isMobile = false;

//   int wholesalerId = 0;
//   Map<String, dynamic> stats = {};
//   List<WholesalerOrder> recentOrders = [];

//   @override
//   void initState() {
//     super.initState();
//     _checkLoginAndLoadData();
//     _checkScreenSize();
//   }

//   void _checkScreenSize() {
//     final width = MediaQuery.of(context).size.width;
//     setState(() => isMobile = width < 1024);
//   }

//   Future<void> _checkLoginAndLoadData() async {
//     final prefs = await SharedPreferences.getInstance();
//     final userJson = prefs.getString('user');
//     if (userJson == null) {
//       Navigator.pushReplacementNamed(context, '/wholelogin');
//       return;
//     }

//     final user = Map<String, dynamic>.from(json.decode(userJson));
//     if (user['role'] != 'wholesaler') {
//       Navigator.pushReplacementNamed(context, '/wholelogin');
//       return;
//     }

//     wholesalerId = user['wholesaler_id'] ?? user['id'];
//     await _fetchDashboardData();
//   }

//   Future<void> _fetchDashboardData() async {
//     try {
//       setState(() => isLoading = true);
//       final data = await _apiService.getWholesalerDashboardSummary(wholesalerId);

//       stats = {
//         'total_revenue': data['total_revenue'] ?? 0,
//         'total_orders': data['total_orders'] ?? 0,
//         'active_products': data['active_products'] ?? 0,
//         'active_retailers': data['active_retailers'] ?? 0,
//       };

//       final orders = data['recent_orders'] as List? ?? [];
//       recentOrders = orders.map((e) => WholesalerOrder.fromJson(e)).toList();
//     } catch (e) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         SnackBar(content: Text("Failed to load data: $e"), backgroundColor: Colors.red),
//       );
//     } finally {
//       setState(() => isLoading = false);
//     }
//   }

//   String formatCurrency(double amount) {
//     return '₹${amount.toStringAsFixed(0).replaceAllMapped(RegExp(r'(\d)(?=(\d{3})+(?!\d))'), (m) => '${m[1]},')}';
//   }

//   Color getStatusColor(String status) {
//     switch (status.toLowerCase()) {
//       case 'delivered': case 'completed': return Colors.green;
//       case 'shipped': case 'out_for_delivery': return Colors.blue;
//       case 'pending': return Colors.orange;
//       case 'cancelled': return Colors.red;
//       default: return Colors.grey;
//     }
//   }

//   @override
//   Widget build(BuildContext context) {
//     if (isLoading) {
//       return const Scaffold(body: Center(child: CircularProgressIndicator()));
//     }

//     return Scaffold(
//       backgroundColor: Colors.grey[50],
//       body: Row(
//         children: [
//           // Sidebar
//           WholesalerSidebar(
//             isCollapsed: isMobile ? false : isSidebarCollapsed,
//             onToggle: () => setState(() => isSidebarCollapsed = !isSidebarCollapsed),
//             isMobile: isMobile,
//           ),

//           // Main Content
//           Expanded(
//             child: Column(
//               children: [
//                 // Header
//                 WholesalerHeader(
//                   title: "Dashboard",
//                   isCollapsed: isSidebarCollapsed,
//                   onMenuTap: () => setState(() => isSidebarCollapsed = !isSidebarCollapsed),
//                 ),

//                 // Body
//                 Expanded(
//                   child: SingleChildScrollView(
//                     padding: const EdgeInsets.all(16),
//                     child: Column(
//                       crossAxisAlignment: CrossAxisAlignment.start,
//                       children: [
//                         // Metric Cards
//                         GridView.count(
//                           crossAxisCount: isMobile ? 2 : 4,
//                           shrinkWrap: true,
//                           physics: const NeverScrollableScrollPhysics(),
//                           mainAxisSpacing: 16,
//                           crossAxisSpacing: 16,
//                           childAspectRatio: 3,
//                           children: [
//                             _metricCard("Total Revenue", formatCurrency(stats['total_revenue'] ?? 0), "+15%", Icons.account_balance_wallet, Colors.green),
//                             _metricCard("Active Products", "${stats['active_products'] ?? 0}", "+8%", Icons.inventory_2, Colors.blue),
//                             _metricCard("Total Orders", "${stats['total_orders'] ?? 0}", "+12%", Icons.shopping_cart, Colors.purple),
//                             _metricCard("Active Retailers", "${stats['active_retailers'] ?? 0}", "+5%", Icons.people, Colors.orange),
//                           ],
//                         ),

//                         const SizedBox(height: 24),

//                         // Recent Orders + Top Products
//                         LayoutBuilder(
//                           builder: (context, constraints) {
//                             if (constraints.maxWidth < 768) {
//                               return Column(
//                                 children: [
//                                   _recentOrdersCard(),
//                                   const SizedBox(height: 24),
//                                   _topProductsCard(),
//                                 ],
//                               );
//                             }
//                             return Row(
//                               crossAxisAlignment: CrossAxisAlignment.start,
//                               children: [
//                                 Expanded(child: _recentOrdersCard()),
//                                 const SizedBox(width: 24),
//                                 Expanded(child: _topProductsCard()),
//                               ],
//                             );
//                           },
//                         ),
//                       ],
//                     ),
//                   ),
//                 ),
//               ],
//             ),
//           ),
//         ],
//       ),
//     );
//   }

//   Widget _metricCard(String title, String value, String change, IconData icon, Color color) {
//     return Card(
//       elevation: 2,
//       child: Padding(
//         padding: const EdgeInsets.all(16),
//         child: Row(
//           mainAxisAlignment: MainAxisAlignment.spaceBetween,
//           children: [
//             Column(
//               crossAxisAlignment: CrossAxisAlignment.start,
//               children: [
//                 Text(title, style: const TextStyle(fontSize: 12, color: Colors.grey)),
//                 const SizedBox(height: 4),
//                 Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
//                 Text(change, style: TextStyle(fontSize: 11, color: change.startsWith('+') ? Colors.green : Colors.red)),
//               ],
//             ),
//             Container(
//               padding: const EdgeInsets.all(12),
//               decoration: BoxDecoration(color: color.withOpacity(0.1), borderRadius: BorderRadius.circular(12)),
//               child: Icon(icon, color: color, size: 28),
//             ),
//           ],
//         ),
//       ),
//     );
//   }

//   Widget _recentOrdersCard() {
//     return Card(
//       child: Padding(
//         padding: const EdgeInsets.all(20),
//         child: Column(
//           crossAxisAlignment: CrossAxisAlignment.start,
//           children: [
//             const Text("Recent Orders", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
//             const SizedBox(height: 16),
//             recentOrders.isEmpty
//                 ? const Center(child: Text("No recent orders"))
//                 : ListView.separated(
//                     shrinkWrap: true,
//                     physics: const NeverScrollableScrollPhysics(),
//                     itemCount: recentOrders.length.clamp(0, 5),
//                     separator: const Divider(),
//                     itemBuilder: (ctx, i) {
//                       final order = recentOrders[i];
//                       return ListTile(
//                         onTap: () => Navigator.pushNamed(context, '/wholesaler/orders/${order.id}'),
//                         leading: CircleAvatar(backgroundColor: Colors.blue[100], child: Text(order.customer[0])),
//                         title: Text("ORD-WH-${order.id}"),
//                         subtitle: Text(order.customer),
//                         trailing: Column(
//                           mainAxisAlignment: MainAxisAlignment.center,
//                           crossAxisAlignment: CrossAxisAlignment.end,
//                           children: [
//                             Container(
//                               padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
//                               decoration: BoxDecoration(color: getStatusColor(order.status).withOpacity(0.1), borderRadius: BorderRadius.circular(12)),
//                               child: Text(order.status, style: TextStyle(color: getStatusColor(order.status), fontSize: 11)),
//                             ),
//                             Text(formatCurrency(order.total ?? 0), style: const TextStyle(fontWeight: FontWeight.bold)),
//                           ],
//                         ),
//                       );
//                     },
//                   ),
//             const SizedBox(height: 12),
//             Center(child: TextButton(onPressed: () => Navigator.pushNamed(context, '/wholesaler/orders'), child: const Text("See All Orders"))),
//           ],
//         ),
//       ),
//     );
//   }

//   Widget _topProductsCard() {
//     final topProducts = [
//       {"name": "iPhone 15 Pro", "category": "Smartphones", "sold": 150, "stock": 25},
//       {"name": "MacBook Air M3", "category": "Laptops", "sold": 89, "stock": 12},
//       {"name": "AirPods Pro", "category": "Accessories", "sold": 76, "stock": 8},
//     ];

//     return Card(
//       child: Padding(
//         padding: const EdgeInsets.all(20),
//         child: Column(
//           crossAxisAlignment: CrossAxisAlignment.start,
//           children: [
//             const Text("Top Products", style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
//             const SizedBox(height: 16),
//             ...topProducts.map((p) => Padding(
//               padding: const EdgeInsets.symmetric(vertical: 8),
//               child: Row(
//                 children: [
//                   Container(width: 4, height: 40, color: Colors.green),
//                   const SizedBox(width: 12),
//                   Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
//                     Text(p['name']!, style: const TextStyle(fontWeight: FontWeight.bold)),
//                     Text(p['category']!, style: const TextStyle(fontSize: 12, color: Colors.grey)),
//                   ])),
//                   Column(children: [
//                     Text("${p['sold']} sold", style: const TextStyle(fontWeight: FontWeight.bold)),
//                     Text("Stock: ${p['stock']}", style: const TextStyle(fontSize: 12)),
//                   ]),
//                 ],
//               ),
//             )),
//             const SizedBox(height: 12),
//             Center(child: TextButton(onPressed: () => Navigator.pushNamed(context, '/wholesaler/products'), child: const Text("View All Products"))),
//           ],
//         ),
//       ),
//     );
//   }
// }