// lib/screens/wholesaler_store_screen.dart
import 'package:flutter/material.dart';
import 'wholesaler_products_screen.dart';

class WholesalerStoreScreen extends StatelessWidget {
  final int wholesalerId;
  const WholesalerStoreScreen({super.key, required this.wholesalerId});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text("Wholesaler Store #$wholesalerId"),
      ),
      body: Center(
        child: ElevatedButton(
          onPressed: () {
            Navigator.pushNamed(
              context,
              '/wholesaler_products',
              arguments: wholesalerId, // pass to products screen
            );
          },
          child: const Text("View Products"),
        ),
      ),
    );
  }
}
