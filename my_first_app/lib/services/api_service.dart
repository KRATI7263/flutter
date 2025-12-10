// // lib/services/api_service.dart
// import 'package:flutter/foundation.dart';
// import 'dart:convert';
// import 'dart:io';
// import 'package:http/http.dart' as http;
// import 'package:file_picker/file_picker.dart';
// import '../models/wholesaler.dart';

// class ApiService {
//   // Change this in production
//  static String get baseUrl {
//     if (kIsWeb) {
//       // Flutter Web (Chrome)
//       return 'http://172.20.10.2:8001';
//       // Agar localhost nahi chale to apna IP daal do:
//       // return 'http://192.168.1.105:5000';
//     } else if (Platform.isAndroid) {
//       // Android Emulator
//       return 'http://172.20.10.2:8001';
//       // Real Android Phone (same WiFi pe)
//       // return 'http://192.168.1.105:5000';
//     } else if (Platform.isIOS) {
//       // iOS Simulator ya Real iPhone (Mac pe)
//       return 'http://172.20.10.2:8001';
//     } else {
//       return 'http://172.20.10.2:8001'; // fallback
//     }
//   }
//   // static const String _baseUrl = 'https://api.marketconnect.in'; // Live (uncomment when deploying)

//   // Optional: Use environment-based URL (recommended for large apps)
//   // static String get baseUrl => _baseUrl;

//   // Common headers
//   static Map<String, String> get _jsonHeaders => {
//         'Content-Type': 'application/json',
//         'Accept': 'application/json',
//       };

//   // Timeout duration
//   static const Duration _timeout = Duration(seconds: 30);

//   // ========================
//   // 1. Get All Wholesalers
//   // ========================
//   // Future<List<Wholesaler>> getWholesalers() async {
//   //   try {
//   //     final response = await http
//   //         .get(Uri.parse('$baseUrl/api/wholesaler/all/paged'), headers: _jsonHeaders)
//   //         .timeout(_timeout);

//   //     if (response.statusCode == 200) {
//   //       final List<dynamic> data = json.decode(response.body);
//   //       return data.map((json) => Wholesaler.fromJson(json)).toList();
//   //     } else {
//   //       throw _handleError(response);
//   //     }
//   //   } catch (e) {
//   //     print('API Error (getWholesalers): $e');
//   //     rethrow;
//   //   }
//   // }


// // NEW METHOD: Get Paginated Wholesalers (Same as Next.js)
//   // ==============================================
  
//   Future<PaginatedWholesalerResponse> getWholesalersPaginated({
//   int page = 1,
//   int limit = 12,
//   String searchTerm = '',
// }) async {
//   try {
//     // YEHI LINE CHANGE KI HAI → "wholesalers" se "wholesaler" (singular)
//     final String url = '$baseUrl/api/wholesaler/all/paged?page=$page&limit=$limit${searchTerm.isNotEmpty ? '&search=$searchTerm' : ''}';

//     print('Fetching from: $url'); // ← Ye print dekh lena console mein

//     final response = await http.get(
//       Uri.parse(url),
//       headers: {
//         'Content-Type': 'application/json',
//         'Accept': 'application/json',
//       },
//     );

//     print('Status: ${response.statusCode}');
//     print('Body: ${response.body}');

//     if (response.statusCode == 200) {
//       final jsonData = json.decode(response.body);
//       return PaginatedWholesalerResponse.fromJson(jsonData);
//     } else {
//       throw Exception('Failed: ${response.statusCode}');
//     }
//   } catch (e) {
//     print('API Error: $e');
//     rethrow;
//   }
// }

//   // ============================
//   // 2. Retailer Summary
//   // ============================
//   Future<Map<String, dynamic>> getRetailerSummary(int retailerId) async {
//     try {
//       final response = await http
//           .get(Uri.parse('$baseUrl/api/retailer/$retailerId/summary'), headers: _jsonHeaders)
//           .timeout(_timeout);

//       if (response.statusCode == 200) {
//         return json.decode(response.body) as Map<String, dynamic>;
//       } else {
//         throw _handleError(response);
//       }
//     } catch (e) {
//       print('API Error (getRetailerSummary): $e');
//       return {'cart_count': 0, 'wishlist_count': 0}; // fallback
//     }
//   }

//   // =================================
//   // 3. Wholesaler Dashboard Summary
//   // =================================
//   Future<Map<String, dynamic>> getWholesalerDashboardSummary(int wholesalerId) async {
//     try {
//       final response = await http
//           .get(Uri.parse('$baseUrl/api/wholesaler/$wholesalerId/dashboard'), headers: _jsonHeaders)
//           .timeout(_timeout);

//       if (response.statusCode == 200) {
//         return json.decode(response.body) as Map<String, dynamic>;
//       } else {
//         throw _handleError(response);
//       }
//     } catch (e) {
//       print('API Error (getWholesalerDashboardSummary): $e');
//       rethrow;
//     }
//   }

// // ADD THIS METHOD - Retailer Login
//   // lib/services/api_service.dart
// // lib/services/api_service.dart

// Future<Map<String, dynamic>> retailerLogin(Map<String, String> credentials) async {
//   try {
//     final response = await http.post(
//       Uri.parse('$baseUrl/api/retailer/login'),
//       headers: {
//         'Content-Type': 'application/json',
//         'Accept': 'application/json',
//       },
//       body: json.encode({
//         'email': credentials['email'],
//         'password': credentials['password'],
//       }),
//     ).timeout(const Duration(seconds: 30));

//     if (response.statusCode == 200) {
//       return json.decode(response.body); // { "token": "...", "user": { ... } }
//     } else {
//       final error = json.decode(response.body);
//       throw Exception(error['message'] ?? 'Invalid email or password');
//     }
//   } catch (e) {
//     print('Login Error: $e');
//     rethrow;
//   }
// }


// // lib/services/api_service.dart

// Future<Map<String, dynamic>> wholesalerLogin(Map<String, String> credentials) async {
//   try {
//     final response = await http.post(
//       Uri.parse('$baseUrl/api/wholesaler/login'),
//       headers: {
//         'Content-Type': 'application/json',
//         'Accept': 'application/json',
//       },
//       body: json.encode({
//         'email': credentials['email'],
//         'password': credentials['password'],
//       }),
//     );

//     if (response.statusCode == 200) {
//       return json.decode(response.body);
//     } else {
//       final error = json.decode(response.body);
//       throw Exception(error['message'] ?? 'Invalid email or password');
//     }
//   } catch (e) {
//     print('Wholesaler Login Error: $e');
//     rethrow;
//   }
// }


//   // =================================================
//   // 4. Submit Driver Interest (With File Upload)
//   // =================================================
//   Future<void> submitDriverInterest({
//     required String fullName,
//     required String email,
//     required String phone,
//     required String licenseNumber,
//     required String vehicleName,
//     required String vehicleNumber,
//     required String description,
//     required String documentType,
//     required PlatformFile documentFile,
//   }) async {
//     final uri = Uri.parse('$baseUrl/api/driver-interest');
//     final request = http.MultipartRequest('POST', uri);

//     // Add text fields
//     request.fields.addAll({
//       'full_name': fullName,
//       'email': email,
//       'phone': phone,
//       'license_number': licenseNumber,
//       'vehicle_name': vehicleName,
//       'vehicle_number': vehicleNumber,
//       'description': description,
//       'document_type': documentType,
//     });

//     // Attach file (supports Mobile + Web)
//     try {
//       if (documentFile.bytes != null) {
//         // Web platform
//         request.files.add(http.MultipartFile.fromBytes(
//           'document',
//           documentFile.bytes!,
//           filename: documentFile.name,
//         ));
//       } else if (documentFile.path != null) {
//         // Android/iOS
//         request.files.add(await http.MultipartFile.fromPath(
//           'document',
//           documentFile.path!,
//           filename: documentFile.name,
//         ));
//       } else {
//         throw Exception("No file data available (bytes or path missing)");
//       }

//       final streamedResponse = await request.send().timeout(_timeout);
//       final response = await http.Response.fromStream(streamedResponse);

//       if (response.statusCode == 200 || response.statusCode == 201) {
//         print('Driver interest submitted successfully!');
//         return;
//       } else {
//         final error = json.decode(response.body);
//         throw Exception(error['message'] ?? 'Submission failed');
//       }
//     } catch (e) {
//       print('submitDriverInterest Error: $e');
//       rethrow;
//     }
//   }

//   // =============================================
//   // Helper: Centralized Error Handling
//   // =============================================
//   Exception _handleError(http.Response response) {
//     try {
//       final error = json.decode(response.body);
//       final message = error['message'] ?? error['error'] ?? 'Unknown error';
//       return Exception("HTTP ${response.statusCode}: $message");
//     } catch (_) {
//       return Exception("HTTP ${response.statusCode}: ${response.reasonPhrase}");
//     }
//   }
// }










// lib/services/api_service.dart

import 'package:flutter/foundation.dart';
import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:file_picker/file_picker.dart';
import '../models/wholesaler.dart';

class ApiService {
  // BASE URL
  static String get baseUrl {
    if (kIsWeb) return 'http://172.20.10.2:8001';
    if (Platform.isAndroid) return 'http://172.20.10.2:8001';
    if (Platform.isIOS) return 'http://172.20.10.2:8001';
    return 'http://172.20.10.2:8001';
  }

  static Map<String, String> get _jsonHeaders => {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      };

  static const Duration _timeout = Duration(seconds: 30);

  // ======================================================
  // 1. GET WHOLESALERS PAGINATED
  // ======================================================
  Future<PaginatedWholesalerResponse> getWholesalersPaginated({
    int page = 1,
    int limit = 12,
    String searchTerm = '',
  }) async {
    try {
      final String url =
          "$baseUrl/api/wholesaler/all/paged?page=$page&limit=$limit${searchTerm.isNotEmpty ? '&search=$searchTerm' : ''}";

      print("Fetching from: $url");

      final response = await http
          .get(Uri.parse(url), headers: _jsonHeaders)
          .timeout(_timeout);

      print("Status: ${response.statusCode}");
      print("Body: ${response.body}");

      if (response.statusCode == 200) {
        final jsonData = json.decode(response.body);
        return PaginatedWholesalerResponse.fromJson(jsonData);
      } else {
        throw Exception("Failed: ${response.statusCode}");
      }
    } catch (e) {
      print("API Error (getWholesalersPaginated): $e");
      rethrow;
    }
  }

  // ======================================================
  // ⭐ NEW METHOD (Fix for your ERROR)
  // FETCH WHOLESALER CATALOG (PAGINATED)
  // ======================================================
  Future<dynamic> getWholesalerCatalogPaginated({
    required int wholesalerId,
    int page = 1,
    int limit = 20,
  }) async {
    try {
      final String url =
          "$baseUrl/api/wholesaler/catalog/paginated?id=$wholesalerId&page=$page&limit=$limit";

      print("Catalog URL → $url");

      final response = await http
          .get(Uri.parse(url), headers: _jsonHeaders)
          .timeout(_timeout);

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception("Failed to load catalog");
      }
    } catch (e) {
      print("Catalog Error: $e");
      rethrow;
    }
  }

  // ======================================================
  // 2. RETAILER SUMMARY
  // ======================================================
  Future<Map<String, dynamic>> getRetailerSummary(int retailerId) async {
    try {
      final response = await http
          .get(
              Uri.parse("$baseUrl/api/retailer/$retailerId/summary"),
              headers: _jsonHeaders)
          .timeout(_timeout);

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw _handleError(response);
      }
    } catch (e) {
      print("API Error (getRetailerSummary): $e");
      return {'cart_count': 0, 'wishlist_count': 0};
    }
  }

  // ======================================================
  // 3. WHOLESALER DASHBOARD SUMMARY
  // ======================================================
  Future<Map<String, dynamic>> getWholesalerDashboardSummary(
      int wholesalerId) async {
    try {
      final response = await http
          .get(
              Uri.parse("$baseUrl/api/wholesaler/$wholesalerId/dashboard"),
              headers: _jsonHeaders)
          .timeout(_timeout);

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw _handleError(response);
      }
    } catch (e) {
      print("API Error (getWholesalerDashboardSummary): $e");
      rethrow;
    }
  }

  // ======================================================
  // 4. RETAILER LOGIN
  // ======================================================
  Future<Map<String, dynamic>> retailerLogin(
      Map<String, String> credentials) async {
    try {
      final response = await http
          .post(
            Uri.parse('$baseUrl/api/retailer/login'),
            headers: _jsonHeaders,
            body: json.encode({
              'email': credentials['email'],
              'password': credentials['password'],
            }),
          )
          .timeout(_timeout);

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        final error = json.decode(response.body);
        throw Exception(error['message'] ?? 'Invalid email or password');
      }
    } catch (e) {
      print('Login Error: $e');
      rethrow;
    }
  }

  // ======================================================
  // 5. WHOLESALER LOGIN
  // ======================================================
  Future<Map<String, dynamic>> wholesalerLogin(
      Map<String, String> credentials) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/api/wholesaler/login'),
        headers: _jsonHeaders,
        body: json.encode({
          'email': credentials['email'],
          'password': credentials['password'],
        }),
      );

      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        final error = json.decode(response.body);
        throw Exception(error['message'] ?? 'Invalid email or password');
      }
    } catch (e) {
      print('Wholesaler Login Error: $e');
      rethrow;
    }
  }

  // ======================================================
  // 6. SUBMIT DRIVER INTEREST (WITH FILE UPLOAD)
  // ======================================================
  Future<void> submitDriverInterest({
    required String fullName,
    required String email,
    required String phone,
    required String licenseNumber,
    required String vehicleName,
    required String vehicleNumber,
    required String description,
    required String documentType,
    required PlatformFile documentFile,
  }) async {
    final uri = Uri.parse('$baseUrl/api/driver-interest');
    final request = http.MultipartRequest("POST", uri);

    request.fields.addAll({
      'full_name': fullName,
      'email': email,
      'phone': phone,
      'license_number': licenseNumber,
      'vehicle_name': vehicleName,
      'vehicle_number': vehicleNumber,
      'description': description,
      'document_type': documentType,
    });

    try {
      if (documentFile.bytes != null) {
        request.files.add(http.MultipartFile.fromBytes(
          "document",
          documentFile.bytes!,
          filename: documentFile.name,
        ));
      } else if (documentFile.path != null) {
        request.files.add(await http.MultipartFile.fromPath(
          "document",
          documentFile.path!,
          filename: documentFile.name,
        ));
      }

      final streamed = await request.send().timeout(_timeout);
      final response = await http.Response.fromStream(streamed);

      if (response.statusCode == 200 || response.statusCode == 201) {
        print('Driver interest submitted successfully');
        return;
      } else {
        throw Exception("Submission failed");
      }
    } catch (e) {
      print("submitDriverInterest Error: $e");
      rethrow;
    }
  }

  // ======================================================
  // 7. ERROR HANDLER
  // ======================================================
  Exception _handleError(http.Response response) {
    try {
      final error = json.decode(response.body);
      return Exception("HTTP ${response.statusCode}: ${error['message']}");
    } catch (_) {
      return Exception("HTTP ${response.statusCode}: ${response.reasonPhrase}");
    }
  }
}
