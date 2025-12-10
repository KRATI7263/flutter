import 'package:flutter/material.dart';

class HeaderWidget extends StatelessWidget {
  final bool isLoggedIn;
  final String? userName;
  final int cartCount;
  final int wishlistCount;
  final VoidCallback onLogout;
  final VoidCallback onAuthPress;

  const HeaderWidget({
    super.key,
    required this.isLoggedIn,
    this.userName,
    required this.cartCount,
    required this.wishlistCount,
    required this.onLogout,
    required this.onAuthPress,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      color: Colors.white,
      child: Row(
        children: [
          const Text("MarketConnect", style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          const Spacer(),
          if (isLoggedIn) ...[
            Text("Hi, $userName!", style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(width: 16),
            _iconButton(Icons.shopping_cart, cartCount),
            const SizedBox(width: 8),
            _iconButton(Icons.favorite, wishlistCount),
            const SizedBox(width: 16),
            OutlinedButton(onPressed: onLogout, child: const Text("Logout")),
          ] else
            ElevatedButton(onPressed: onAuthPress, child: const Text("Login / Register")),
        ],
      ),
    );
  }

  Widget _iconButton(IconData icon, int count) {
    return Stack(
      children: [
        IconButton(onPressed: () {}, icon: Icon(icon)),
        if (count > 0)
          Positioned(
            right: 6,
            top: 6,
            child: Container(
              padding: const EdgeInsets.all(4),
              decoration: const BoxDecoration(color: Colors.red, shape: BoxShape.circle),
              child: Text("$count", style: const TextStyle(color: Colors.white, fontSize: 10)),
            ),
          ),
      ],
    );
  }
}