// // lib/widgets/custom_buttons.dart
// import 'package:flutter/material.dart';
// import 'package:my_first_app/screens/logistic_interest_form.dart';
// import 'package:my_first_app/screens/wholesale_register_page.dart';
// import '../screens/retailer_register_page.dart';

// class CustomButtons extends StatelessWidget {
//   final VoidCallback? onVendorPressed;
//   final VoidCallback? onWholesalerPressed;   // NEW
//   final VoidCallback? onDeliveryPressed;

//   const CustomButtons({
//     super.key,
//     this.onVendorPressed,
//     this.onWholesalerPressed,
//     this.onDeliveryPressed,
//   });

//   @override
//   Widget build(BuildContext context) {
//     return Column(
//       children: [
//         // 1. Vendor Button
//         SizedBox(
//           width: double.infinity,
//           height: 55,
//           child: ElevatedButton(
//             onPressed: onVendorPressed ??
//                 () {
//                   Navigator.push(
//                     context,
//                     MaterialPageRoute(
//                       builder: (context) => const RegisterRetailerScreen(),
//                     ),
//                   );
//                 },
//             style: ElevatedButton.styleFrom(
//               backgroundColor: Colors.white,
//               foregroundColor: const Color.fromARGB(255, 4, 41, 96),
//               shape: RoundedRectangleBorder(
//                 borderRadius: BorderRadius.circular(10),
//               ),
//               elevation: 2,
//             ),
//             child: const Text(
//               'Sign Up as a Vendor',
//               style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
//             ),
//           ),
//         ),

//         const SizedBox(height: 15),

//         // 2. Wholesaler Button (NEW)
//         SizedBox(
//           width: double.infinity,
//           height: 55,
//           child: ElevatedButton(
//             onPressed: onWholesalerPressed ??
//                 () {
//                   // Same form as Vendor
//                   Navigator.push(
//                     context,
//                     MaterialPageRoute(
//                       builder: (context) => const WholesaleRegisterPage(),
//                     ),
//                   );
//                 },
//             style: ElevatedButton.styleFrom(
//               backgroundColor: const Color(0xFFFFD700), // Gold color for Wholesaler
//               foregroundColor: Colors.black87,
//               shape: RoundedRectangleBorder(
//                 borderRadius: BorderRadius.circular(10),
//               ),
//               elevation: 3,
//             ),
//             child: const Text(
//               'Sign Up as a Wholesaler',
//               style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
//             ),
//           ),
//         ),

//         const SizedBox(height: 15),

//         // 3. Delivery Partner Button
//         SizedBox(
//           width: double.infinity,
//           height: 55,
//           child: ElevatedButton(
//             onPressed: onDeliveryPressed ??
//                 () {
//                   Navigator.push(
//                     context,
//                     MaterialPageRoute(
//                       builder: (context) => const LogisticInterestForm(), // YE HI CHANGE KIYA
//                     ),
//                   );
//                 },
//             style: ElevatedButton.styleFrom(
//               backgroundColor: Colors.green[700], // Green for Delivery
//               foregroundColor: Colors.white,
//               shape: RoundedRectangleBorder(
//                 borderRadius: BorderRadius.circular(10),
//               ),
//               elevation: 3,
//             ),
//             child: const Text(
//               'Join as a Delivery Partner',
//               style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
//             ),
//           ),
//         ),
//       ],
//     );
//   }
// }












// lib/widgets/custom_buttons.dart
import 'package:flutter/material.dart';

import '../screens/retailer_register_page.dart';
import '../screens/wholesale_register_page.dart';
import '../screens/logistic_interest_form.dart';

class CustomButtons extends StatelessWidget {
  /// Optional callbacks – if not provided, default navigation will be used
  final VoidCallback? onVendorPressed;
  final VoidCallback? onWholesalerPressed;
  final VoidCallback? onDeliveryPressed;

  const CustomButtons({
    super.key,
    this.onVendorPressed,
    this.onWholesalerPressed,
    this.onDeliveryPressed,
  });

  @override
  Widget build(BuildContext context) {
    // Using Theme.of(context) to respect your global theme
    final theme = Theme.of(context);

    return Column(
      children: [
        // 1. Sign Up as Vendor (Retailer)
        SizedBox(
          width: double.infinity,
          height: 56,
          child: ElevatedButton(
            onPressed: onVendorPressed ??
                () => Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => const RetailerRegisterPage(),
                      ),
                    ),
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.white,
              foregroundColor: const Color(0xFF042960), // Deep navy
              elevation: 4,
              shadowColor: Colors.black26,
              side: const BorderSide(color: Color(0xFFE1E5EA), width: 1.5),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text(
              'Sign Up as a Vendor',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                letterSpacing: 0.3,
              ),
            ),
          ),
        ),

        const SizedBox(height: 16),

        // 2. Sign Up as Wholesaler
        SizedBox(
          width: double.infinity,
          height: 56,
          child: ElevatedButton(
            onPressed: onWholesalerPressed ??
                () => Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => const WholesaleRegisterPage(),
                      ),
                    ),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFFFFD700), // Premium Gold
              foregroundColor: Colors.black87,
              elevation: 5,
              shadowColor: Colors.amber.withOpacity(0.6),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text(
              'Sign Up as a Wholesaler',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.5,
              ),
            ),
          ),
        ),

        const SizedBox(height: 16),

        // 3. Join as Delivery Partner
        SizedBox(
          width: double.infinity,
          height: 56,
          child: ElevatedButton(
            onPressed: onDeliveryPressed ??
                () => Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => const LogisticInterestForm(),
                      ),
                    ),
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF2E7D32), // Deep Green (Material Green 800)
              foregroundColor: Colors.white,
              elevation: 5,
              shadowColor: Colors.green.withOpacity(0.5),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
            child: const Text(
              'Join as a Delivery Partner',
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.4,
              ),
            ),
          ),
        ),
      ],
    );
  }
}