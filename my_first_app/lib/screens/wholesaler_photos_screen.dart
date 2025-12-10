// // lib/screens/wholesaler_photos_screen.dart

// import 'package:flutter/material.dart';
// import '../services/api_service.dart';
// import '../models/wholesaler.dart';

// class WholesalerPhotosScreen extends StatefulWidget {
//   final int wholesalerId;
//   const WholesalerPhotosScreen({super.key, required this.wholesalerId});

//   @override
//   State<WholesalerPhotosScreen> createState() =>
//       _WholesalerPhotosScreenState();
// }

// class _WholesalerPhotosScreenState extends State<WholesalerPhotosScreen> {
//   final ApiService api = ApiService();
//   Wholesaler? wholesaler;
//   bool loading = true;

//   @override
//   void initState() {
//     super.initState();
//     _loadData();
//   }

//   Future<void> _loadData() async {
//     try {
//       final response = await api.getWholesalerPhotosPaginated(
//   wholesalerId: widget.wholesalerId,
//   page: 1,
//   limit: 50,
//   category: "",
//   search: "",
// );


//       setState(() {
//         wholesaler = response.wholesaler;
//         loading = false;
//       });
//     } catch (e) {
//       setState(() => loading = false);
//       print("Error loading wholesaler: $e");
//     }
//   }

//   @override
//   Widget build(BuildContext context) {
//     return Scaffold(
//       appBar: AppBar(
//         title: const Text("Shop Images"),
//       ),
//       body: loading
//           ? const Center(child: CircularProgressIndicator())
//           : wholesaler == null
//               ? const Center(child: Text("Wholesaler Not Found"))
//               : GridView.builder(
//                   padding: const EdgeInsets.all(16),
//                   itemCount: wholesaler!.shopImages.length,
//                   gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
//                     crossAxisCount: 2,
//                     crossAxisSpacing: 12,
//                     mainAxisSpacing: 12,
//                   ),
//                   itemBuilder: (_, i) {
//                     final img = wholesaler!.shopImages[i];
//                     return Container(
//                       decoration: BoxDecoration(
//                         borderRadius: BorderRadius.circular(14),
//                         image: DecorationImage(
//                           image: NetworkImage(img.url),
//                           fit: BoxFit.cover,
//                         ),
//                       ),
//                     );
//                   },
//                 ),
//     );
//   }
// }
