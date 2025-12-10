// lib/main.dart
import 'package:flutter/material.dart';
import 'package:my_first_app/screens/retailer_login_page.dart';
import 'package:my_first_app/screens/retailer_register_page.dart';
import 'package:my_first_app/screens/wholesaler_login_page.dart';
import 'screens/welcome_screen.dart';
import 'screens/wholesale_register_page.dart';
import 'screens/all_wholesalers_screen.dart';
import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'screens/wholesaler_products_screen.dart';
import 'screens/product_detail_screen.dart';
import 'screens/wholesaler_photos_screen.dart';
import 'screens/wholesaler_store_screen.dart';



void main() {
  runApp(const MyApp());
}

/// Root widget of the application
class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'MarketConnect',
      debugShowCheckedModeBanner: false,

      // App Theme
      theme: ThemeData(
        primaryColor: const Color(0xFF367FE1),
        fontFamily: 'Inter',
        scaffoldBackgroundColor: const Color(0xFFF7F8FA),
        inputDecorationTheme: InputDecorationTheme(
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: const BorderSide(color: Color(0xFFE1E5EA)),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: const BorderSide(color: Color(0xFFE1E5EA)),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: const BorderSide(color: Color(0xFF367FE1), width: 2),
          ),
          errorBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
            borderSide: const BorderSide(color: Colors.red),
          ),
          filled: true,
          fillColor: Colors.white,
          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          labelStyle: const TextStyle(color: Colors.black54),
        ),
        elevatedButtonTheme: ElevatedButtonThemeData(
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF367FE1),
            foregroundColor: Colors.white,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            padding: const EdgeInsets.symmetric(vertical: 16),
            textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
            elevation: 2,
          ),
        ),
        textTheme: const TextTheme(
          bodyMedium: TextStyle(color: Colors.black87),
          titleLarge: TextStyle(fontWeight: FontWeight.bold),
        ),
        appBarTheme: const AppBarTheme(
          backgroundColor: Colors.transparent,
          elevation: 0,
          centerTitle: true,
          foregroundColor: Colors.black87,
          titleTextStyle: TextStyle(color: Colors.black87, fontSize: 20, fontWeight: FontWeight.bold),
        ),
        useMaterial3: true,
      ),

      // ROUTES
      initialRoute: '/',
      routes: {
        '/': (context) =>  WelcomeScreen(),
        '/register': (context) =>  RetailerRegisterPage(),
        '/retailer_login': (context) => RetailerLoginPage(),
        '/retailer_register': (context) => const RetailerRegisterPage(),
        '/wholesale_register': (context) =>  WholesaleRegisterPage(),
        '/wholesaler_login': (context) => const WholesalerLoginPage(),
        '/all_wholesalers': (context) =>  AllWholesalersScreen(),
        '/wholesaler_dashboard': (context) => AllWholesalersScreen(),
        '/get_started': (context) =>  WelcomeScreen(),
        "/wholesaler_products": (ctx) => WholesalerProductsScreen(
        wholesalerId: ModalRoute.of(ctx)!.settings.arguments as int),
        "/product_detail": (ctx) => const ProductDetailScreen(),
        // "/wholesaler_photos": (ctx) =>
        // WholesalerPhotosScreen(
        // wholesalerId: ModalRoute.of(ctx)!.settings.arguments as int),
        
      },

      // AUTO REDIRECT AFTER REGISTRATION
      builder: (context, child) {
        return _AutoRedirectWrapper(child: child);
      },
    );
  }
}

// AUTO REDIRECT AFTER SUCCESSFUL REGISTRATION
class _AutoRedirectWrapper extends StatefulWidget {
  final Widget? child;
  const _AutoRedirectWrapper({this.child});

  @override
  State<_AutoRedirectWrapper> createState() => _AutoRedirectWrapperState();
}

class _AutoRedirectWrapperState extends State<_AutoRedirectWrapper> {
  @override
  void initState() {
    super.initState();
    _checkRegistrationAndRedirect();
  }

  Future<void> _checkRegistrationAndRedirect() async {
    final prefs = await SharedPreferences.getInstance();
    final justRegistered = prefs.getBool('just_registered') ?? false;

    if (justRegistered && mounted) {
      await prefs.remove('just_registered'); // Clear flag
      // Navigator.pushNamedAndRemoveUntil(context, '/all_wholesaler/all/paged', (route) => false);
      Navigator.pushNamedAndRemoveUntil(context, '/all_wholesalers', (route) => false);

    }
  }

  @override
  Widget build(BuildContext context) {
    return widget.child ?? const SizedBox.shrink();
  }
}