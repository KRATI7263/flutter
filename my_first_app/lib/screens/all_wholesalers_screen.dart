// lib/screens/all_wholesalers_screen.dart

import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/wholesaler.dart';

class AllWholesalersScreen extends StatefulWidget {
  const AllWholesalersScreen({super.key});

  @override
  State<AllWholesalersScreen> createState() => _AllWholesalersScreenState();
}

class _AllWholesalersScreenState extends State<AllWholesalersScreen> {
  final ApiService _apiService = ApiService();
  List<Wholesaler> wholesalers = [];
  bool isLoading = true;
  int totalPages = 1;
  int totalItems = 0;
  final TextEditingController _searchController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _fetchWholesalers();
  }

  Future<void> _fetchWholesalers() async {
  setState(() => isLoading = true);
  try {
    final response = await _apiService.getWholesalersPaginated(
      page: 1,
      limit: 50,
      searchTerm: _searchController.text.trim(), // ← ab search bhi kaam karega!
    );

    setState(() {
      wholesalers = response.data;
      totalPages = response.pagination.totalPages;
      totalItems = response.pagination.total ?? 0; // optional
      isLoading = false;
    });
  } catch (e) {
    setState(() => isLoading = false);
    print("Error loading wholesalers: $e");
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text("Failed to load wholesalers")),
    );
  }
}
  void _navigateToStore(int wholesalerId) {
    Navigator.pushNamed(context, '/wholesaler_store', arguments: wholesalerId,);
  }

  String _getInitials(String name) {
    final parts = name.trim().split(' ');
    if (parts.length > 1) {
      return parts.take(2).map((e) => e[0]).join().toUpperCase();
    }
    return name.substring(0, name.length.clamp(0, 2)).toUpperCase();
  }

  Color _getRandomColor(String name) {
    final colors = [
      Colors.purple,
      Colors.blue,
      Colors.teal,
      Colors.green,
      Colors.orange,
      Colors.red,
      Colors.indigo,
    ];
    return colors[name.hashCode % colors.length];
  }

  @override
  Widget build(BuildContext context) {
    final filteredWholesalers = wholesalers
        .where((w) => w.name.toLowerCase().contains(_searchController.text.toLowerCase()))
        .toList();

    return Scaffold(
      backgroundColor: const Color(0xFFF8F9FA),
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        title: const Text("MarketConnect", style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
        actions: [
          IconButton(onPressed: () {}, icon: const Icon(Icons.favorite_border, color: Colors.black)),
          IconButton(onPressed: () {}, icon: const Icon(Icons.shopping_cart_outlined, color: Colors.black)),
          const SizedBox(width: 10),
        ],
      ),
      body: isLoading
          ? const Center(child: CircularProgressIndicator())
          : SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Hero Section
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(32),
                    decoration: BoxDecoration(
                      gradient: const LinearGradient(
                        colors: [Color(0xFF667eea), Color(0xFF764ba2)],
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                      ),
                      borderRadius: BorderRadius.circular(24),
                    ),
                    child: Column(
                      children: [
                        const Text(
                          "Source from Verified Wholesalers",
                          style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: Colors.white),
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 12),
                        const Text(
                          "Connect directly with certified suppliers. Get competitive prices, bulk discounts, and reliable delivery for your business.",
                          style: TextStyle(fontSize: 16, color: Colors.white70),
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 32),

                        // Stats Row
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                          children: [
                            _buildStat("100+", "Verified Suppliers", Icons.verified_user),
                            _buildStat("5K+", "Products Available", Icons.inventory_2),
                            _buildStat("100%", "Quality Verified", Icons.verified),
                            _buildStat("24/7", "Support", Icons.headset_mic),
                          ],
                        ),
                      ],
                    ),
                  ),

                  const SizedBox(height: 32),

                  // Search Bar
                  TextField(
                    controller: _searchController,
                    onChanged: (val) => setState(() {}),
                    decoration: InputDecoration(
                      hintText: "Search for wholesalers...",
                      prefixIcon: const Icon(Icons.search),
                      filled: true,
                      fillColor: Colors.white,
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(16),
                        borderSide: BorderSide.none,
                      ),
                      contentPadding: const EdgeInsets.symmetric(vertical: 16),
                    ),
                  ),

                  const SizedBox(height: 32),

                  // Wholesalers List
                  ...filteredWholesalers.map((w) {
                    final initials = _getInitials(w.name);
                    final color = _getRandomColor(w.name);

                    return Container(
                      margin: const EdgeInsets.only(bottom: 16),
                      padding: const EdgeInsets.all(20),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(20),
                        boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.05), blurRadius: 10)],
                      ),
                      child: Row(
                        children: [
                          // Avatar
                          CircleAvatar(
                            radius: 32,
                            backgroundColor: color,
                            child: Text(
                              initials,
                              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.white),
                            ),
                          ),
                          const SizedBox(width: 16),

                          // Info
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  w.name,
                                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  "${w.city ?? 'India'}, ${w.state ?? ''}",
                                  style: TextStyle(color: Colors.grey[600]),
                                ),
                                const SizedBox(height: 8),
                                Text(
                                  "${w.productCount ?? 0} Products",
                                  style: const TextStyle(color: Colors.blue, fontWeight: FontWeight.w500),
                                ),
                              ],
                            ),
                          ),

                          // View Button
                          ElevatedButton(
                            onPressed: () => _navigateToStore(w.id),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: Colors.blue[700],
                              foregroundColor: Colors.white,
                              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                            ),
                            child: const Text("View"),
                          ),
                        ],
                      ),
                    );
                  }).toList(),

                  if (filteredWholesalers.isEmpty)
                    const Center(
                      child: Padding(
                        padding: EdgeInsets.all(40),
                        child: Text("No wholesalers found", style: TextStyle(fontSize: 18, color: Colors.grey)),
                      ),
                    ),
                ],
              ),
            ),
    );
  }

  Widget _buildStat(String value, String label, IconData icon) {
    return Column(
      children: [
        Icon(icon, size: 36, color: Colors.white),
        const SizedBox(height: 8),
        Text(value, style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold, color: Colors.white)),
        Text(label, style: const TextStyle(color: Colors.white70)),
      ],
    );
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }
}