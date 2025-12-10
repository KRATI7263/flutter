import 'package:flutter/material.dart';

class FooterWidget extends StatelessWidget {
  const FooterWidget({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(24),
      color: Colors.grey.shade100,
      child: const Center(
        child: Text(
          "© 2025 MarketConnect. All rights reserved.",
          style: TextStyle(color: Colors.grey, fontSize: 12),
        ),
      ),
    );
  }
}