// lib/screens/wholesaler_products_screen.dart

import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/product.dart';

class WholesalerProductsScreen extends StatefulWidget {
  final int wholesalerId;

  const WholesalerProductsScreen({
    super.key,
    required this.wholesalerId,
  });

  @override
  State<WholesalerProductsScreen> createState() =>
      _WholesalerProductsScreenState();
}

class _WholesalerProductsScreenState extends State<WholesalerProductsScreen> {
  final ApiService api = ApiService();

  List<Product> products = [];
  bool loading = true;

  @override
  void initState() {
    super.initState();
    _fetchProducts();
  }

  Future<void> _fetchProducts() async {
    try {
     final response = await api.getWholesalerCatalogPaginated(
  wholesalerId: widget.wholesalerId,
  page: 1,
  limit: 50,
);



      setState(() {
        products = response.products;
        loading = false;
      });
    } catch (e) {
      setState(() => loading = false);
      debugPrint("Product load error: $e");
    }
  }

  void _openProduct(Product p) {
    Navigator.pushNamed(context, "/product_detail", arguments: p);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Products"),
      ),
      body: loading
          ? const Center(child: CircularProgressIndicator())
          : GridView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: products.length,
              gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                crossAxisCount: 2,
                childAspectRatio: .68,
                crossAxisSpacing: 12,
                mainAxisSpacing: 12,
              ),
              itemBuilder: (_, i) {
                final p = products[i];

                return InkWell(
                  onTap: () => _openProduct(p),
                  child: Container(
                    padding: const EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(14),
                      boxShadow: [
                        BoxShadow(
                          blurRadius: 5,
                          color: Colors.black.withValues(alpha: 0.08),
                        ),
                      ],
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        AspectRatio(
                          aspectRatio: 1,
                          child: Image.network(
                            p.image ?? "", // FIX: product model uses `image`
                            fit: BoxFit.cover,
                            errorBuilder: (_, __, ___) => const Icon(
                              Icons.image_not_supported,
                              size: 50,
                              color: Colors.grey,
                            ),
                          ),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          p.name,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontWeight: FontWeight.bold,
                            fontSize: 14,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          "₹${p.price ?? 0}",
                          style: const TextStyle(
                            color: Colors.blue,
                            fontSize: 16,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
    );
  }
}
