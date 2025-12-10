// // lib/screens/welcome_screen.dart
// import 'package:flutter/material.dart';
// import '../widgets/custom_buttons.dart';

// class WelcomeScreen extends StatelessWidget {
//   const WelcomeScreen({super.key});

//   @override
//   Widget build(BuildContext context) {
//     return Scaffold(
//       backgroundColor: const Color.fromARGB(255, 4, 41, 96),
//       body: SafeArea(
//         child: SingleChildScrollView(
//           child: Padding(
//             padding: const EdgeInsets.all(24.0),
//             child: Column(
//               children: [
//                 // Logo + Title
//                 Row(
//                   children: const [
//                     Icon(Icons.local_shipping, color: Colors.white, size: 32),
//                     SizedBox(width: 10),
//                     Text(
//                       'MarketConnect',
//                       style: TextStyle(
//                         fontSize: 24,
//                         fontWeight: FontWeight.bold,
//                         color: Colors.white,
//                         letterSpacing: 1.1,
//                       ),
//                     ),
//                   ],
//                 ),

//                 const SizedBox(height: 60),

//                 // Main Heading
//                 RichText(
//                   textAlign: TextAlign.center,
//                   text: const TextSpan(
//                     children: [
//                       TextSpan(
//                         text: 'The Ultimate\n',
//                         style: TextStyle(
//                           fontSize: 32,
//                           fontWeight: FontWeight.w900,
//                           height: 1.3,
//                           color: Colors.white,
//                         ),
//                       ),
//                       TextSpan(
//                         text: 'Connection for\nVendors and\nDelivery Partners.',
//                         style: TextStyle(
//                           fontSize: 32,
//                           fontWeight: FontWeight.w800,
//                           height: 1.3,
//                           color: Colors.white,
//                         ),
//                       ),
//                     ],
//                   ),
//                 ),

//                 const SizedBox(height: 30),

//                 const Text(
//                   'Grow your business and streamline your deliveries',
//                   style: TextStyle(
//                     fontSize: 18,
//                     color: Color.fromRGBO(255, 255, 255, 0.541),
//                     height: 1.5,
//                   ),
//                   textAlign: TextAlign.center,
//                 ),

//                 const SizedBox(height: 40),

//                 // Image
//                 Container(
//                   width: 250,
//                   height: 180,
//                   decoration: BoxDecoration(
//                     color: Colors.white,
//                     borderRadius: BorderRadius.circular(12),
//                     image: const DecorationImage(
//                       image: AssetImage('assets/images/bg.png'),
//                       fit: BoxFit.cover,
//                     ),
//                   ),
//                 ),

//                 const SizedBox(height: 40),

//                 // Buttons
//                 const CustomButtons(),
//               ],
//             ),
//           ),
//         ),
//       ),
//     );
//   }
// }
















// lib/screens/welcome_screen.dart
import 'package:flutter/material.dart';
import '../widgets/custom_buttons.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color.fromARGB(255, 4, 41, 96),
      body: SafeArea(
        child: SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24.0),
            child: Column(
              children: [
                // Logo + Title
                Row(
                  children: const [
                    Icon(Icons.local_shipping, color: Colors.white, size: 32),
                    SizedBox(width: 10),
                    Text(
                      'MarketConnect',
                      style: TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.bold,
                        color: Colors.white,
                        letterSpacing: 1.1,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 60),

                // Main Heading
                RichText(
                  textAlign: TextAlign.center,
                  text: const TextSpan(
                    children: [
                      TextSpan(
                        text: 'The Ultimate\n',
                        style: TextStyle(
                          fontSize: 32,
                          fontWeight: FontWeight.w900,
                          height: 1.3,
                          color: Colors.white,
                        ),
                      ),
                      TextSpan(
                        text: 'Connection for\nVendors and\nDelivery Partners.',
                        style: TextStyle(
                          fontSize: 32,
                          fontWeight: FontWeight.w800,
                          height: 1.3,
                          color: Colors.white,
                        ),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 30),

                const Text(
                  'Grow your business and streamline your deliveries',
                  style: TextStyle(
                    fontSize: 18,
                    color: Color.fromRGBO(255, 255, 255, 0.541),
                    height: 1.5,
                  ),
                  textAlign: TextAlign.center,
                ),

                const SizedBox(height: 40),

                // Image
                Container(
                  width: 250,
                  height: 180,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12),
                    image: const DecorationImage(
                      image: AssetImage('assets/images/bg.png'),
                      fit: BoxFit.cover,
                    ),
                  ),
                ),

                const SizedBox(height: 40),

                // ⭐ GET STARTED BUTTON ADDED HERE
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: () {
                      Navigator.pushNamed(context, '/all_wholesalers');
                    },
                    style: ElevatedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                      backgroundColor: Colors.white,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14),
                      ),
                    ),
                    child: const Text(
                      "Get Started",
                      style: TextStyle(
                        color: Color(0xFF042960),
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                ),

                const SizedBox(height: 20),

                // Existing Buttons Below It
                const CustomButtons(),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
