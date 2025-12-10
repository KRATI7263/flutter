// // lib/screens/retailer_register_page.dart
// // lib/screens/retailer_register_page.dart

// import 'dart:convert';
// import 'package:flutter/material.dart';
// import 'package:shared_preferences/shared_preferences.dart';

// class RetailerRegisterPage extends StatefulWidget {
//   const RetailerRegisterPage({super.key});

//   @override
//   State<RetailerRegisterPage> createState() => _RetailerRegisterPageState();
// }

// class _RetailerRegisterPageState extends State<RetailerRegisterPage> {
//   final _formKey = GlobalKey<FormState>();
//   int _currentStep = 0;
//   bool _isSubmitting = false;

//   // Controllers
//   final _shopNameCtrl = TextEditingController();
//   final _address1Ctrl = TextEditingController();
//   final _address2Ctrl = TextEditingController();
//   final _cityCtrl = TextEditingController();
//   final _pincodeCtrl = TextEditingController();
//   String? _selectedState;

//   final _fullNameCtrl = TextEditingController();
//   final _emailCtrl = TextEditingController();
//   final _phoneCtrl = TextEditingController();
//   final _passwordCtrl = TextEditingController();
//   final _confirmPasswordCtrl = TextEditingController();

//   String? _businessType;
//   final List<String> _selectedCategories = [];
//   final _gstCtrl = TextEditingController();
//   final _panCtrl = TextEditingController();
//   bool _agreedToTerms = false;

//   final List<String> indianStates = [
//     "Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Gujarat", "Uttar Pradesh",
//     "West Bengal", "Rajasthan", "Andhra Pradesh", "Telangana", "Kerala", "Punjab",
//     "Haryana", "Bihar", "Odisha", "Jharkhand", "Chhattisgarh", "Uttarakhand"
//   ];

//   final List<String> categories = [
//     "Electronics", "Clothing", "Grocery", "Furniture", "Books", "Beauty", "Sports", "Toys", "Stationery"
//   ];

//   void _nextStep() {
//     if (!_formKey.currentState!.validate()) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         const SnackBar(content: Text("Please fill all required fields correctly"), backgroundColor: Colors.red),
//       );
//       return;
//     }

//     if (_currentStep == 2) {
//       if (!_agreedToTerms) {
//         ScaffoldMessenger.of(context).showSnackBar(
//           const SnackBar(content: Text("Please agree to Terms & Conditions"), backgroundColor: Colors.red),
//         );
//         return;
//       }
//       _submitRegistration();
//     } else {
//       setState(() => _currentStep++);
//     }
//   }

//   Future<void> _submitRegistration() async {
//     if (_isSubmitting) return;
//     setState(() => _isSubmitting = true);

//     try {
//       await Future.delayed(const Duration(seconds: 1)); // Simulate API

//       final prefs = await SharedPreferences.getInstance();
//       final userData = {
//         "id": DateTime.now().millisecondsSinceEpoch.toString(),
//         "role": "retailer",
//         "full_name": _fullNameCtrl.text,
//         "shop_name": _shopNameCtrl.text,
//         "email": _emailCtrl.text,
//         "phone": _phoneCtrl.text,
//         "address": {
//           "line1": _address1Ctrl.text,
//           "line2": _address2Ctrl.text,
//           "city": _cityCtrl.text,
//           "state": _selectedState,
//           "pincode": _pincodeCtrl.text,
//         },
//         "gst_number": _gstCtrl.text,
//         "pan_number": _panCtrl.text,
//         "business_type": _businessType,
//         "categories": _selectedCategories,
//         "registered_at": DateTime.now().toIso8601String(),
//       };

//       await prefs.setString('user_data', jsonEncode(userData));

//       if (!mounted) return;

//       ScaffoldMessenger.of(context).showSnackBar(
//         const SnackBar(
//           content: Text("Registration Successful! Welcome to MarketConnect"),
//           backgroundColor: Colors.green,
//         ),
//       );

//       Navigator.pushNamedAndRemoveUntil(context, '/all_wholesalers', (route) => false);
//     } catch (e) {
//       ScaffoldMessenger.of(context).showSnackBar(
//         SnackBar(content: Text("Error: $e"), backgroundColor: Colors.red),
//       );
//     } finally {
//       if (mounted) setState(() => _isSubmitting = false);
//     }
//   }

//   @override
//   Widget build(BuildContext context) {
//     return Scaffold(
//       backgroundColor: Colors.white,
//       appBar: AppBar(
//         backgroundColor: Colors.white,
//         elevation: 0,
//         leading: IconButton(
//           icon: const Icon(Icons.arrow_back, color: Colors.black),
//           onPressed: () => Navigator.pop(context),
//         ),
//         title: const Text("Create Retailer Account", style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
//       ),
//       body: Column(
//         children: [
//           // Progress Dots
//           Padding(
//             padding: const EdgeInsets.symmetric(vertical: 20),
//             child: Row(
//               mainAxisAlignment: MainAxisAlignment.center,
//               children: List.generate(3, (i) {
//                 bool active = i <= _currentStep;
//                 return Row(
//                   children: [
//                     CircleAvatar(
//                       radius: 16,
//                       backgroundColor: active ? Colors.blue.shade700 : Colors.grey.shade300,
//                       child: active && i < _currentStep
//                           ? const Icon(Icons.check, color: Colors.white, size: 18)
//                           : Text("${i + 1}", style: TextStyle(color: active ? Colors.white : Colors.black, fontWeight: FontWeight.bold)),
//                     ),
//                     if (i < 2)
//                       Container(width: 60, height: 4, color: i < _currentStep ? Colors.blue.shade700 : Colors.grey.shade300),
//                   ],
//                 );
//               }),
//             ),
//           ),

//           // Main Form - Scrollable & Smooth
//           Expanded(
//             child: Form(
//               key: _formKey,
//               child: ListView(
//                 padding: const EdgeInsets.all(20),
//                 children: [
//                   // Step 1: Store Info
//                   if (_currentStep == 0) ...[
//                     _buildField("Shop Name *", _shopNameCtrl, validator: (v) => v!.isEmpty ? "Required" : null),
//                     _buildField("Address Line 1 *", _address1Ctrl, validator: (v) => v!.isEmpty ? "Required" : null),
//                     _buildField("Address Line 2 (Optional)", _address2Ctrl),
//                     Row(
//                       children: [
//                         Expanded(child: _buildField("City *", _cityCtrl, validator: (v) => v!.isEmpty ? "Required" : null)),
//                         const SizedBox(width: 12),
//                         Expanded(child: _buildField("Pincode *", _pincodeCtrl, keyboardType: TextInputType.number, validator: (v) => v!.length != 6 ? "6 digits" : null)),
//                       ],
//                     ),
//                     DropdownButtonFormField<String>(
//                       value: _selectedState,
//                       decoration: const InputDecoration(labelText: "State *", filled: true, fillColor: Color(0xFFF9FAFB), border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12)))),
//                       items: indianStates.map((s) => DropdownMenuItem(value: s, child: Text(s))).toList(),
//                       validator: (v) => v == null ? "Required" : null,
//                       onChanged: (v) => setState(() => _selectedState = v),
//                     ),
//                   ],

//                   // Step 2: Contact Details
//                   if (_currentStep == 1) ...[
//                     _buildField("Full Name *", _fullNameCtrl, validator: (v) => v!.trim().split(' ').length < 2 ? "Enter full name" : null),
//                     _buildField("Email *", _emailCtrl, keyboardType: TextInputType.emailAddress, validator: (v) => !v!.contains("@") || !v.contains(".") ? "Invalid email" : null),
//                     _buildField("Phone *", _phoneCtrl, keyboardType: TextInputType.phone, validator: (v) => v!.length != 10 ? "10 digits" : null),
//                     _buildField("Password *", _passwordCtrl, obscure: true, validator: (v) => v!.length < 6 ? "Min 6 characters" : null),
//                     _buildField("Confirm Password *", _confirmPasswordCtrl, obscure: true, validator: (v) => v != _passwordCtrl.text ? "Passwords do not match" : null),
//                   ],

//                   // Step 3: Business Info
//                   if (_currentStep == 2) ...[
//                     DropdownButtonFormField<String>(
//                       value: _businessType,
//                       decoration: const InputDecoration(labelText: "Business Type *", filled: true, fillColor: Color(0xFFF9FAFB), border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12)))),
//                       items: ["Retail", "Wholesale", "Distributor", "Reseller"].map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
//                       validator: (v) => v == null ? "Required" : null,
//                       onChanged: (v) => setState(() => _businessType = v),
//                     ),
//                     const SizedBox(height: 16),
//                     const Text("Product Categories You Deal In *", style: TextStyle(fontWeight: FontWeight.w600, fontSize: 16)),
//                     const SizedBox(height: 12),
//                     Wrap(
//                       spacing: 10,
//                       runSpacing: 10,
//                       children: categories.map((cat) {
//                         final selected = _selectedCategories.contains(cat);
//                         return FilterChip(
//                           label: Text(cat),
//                           selected: selected,
//                           selectedColor: Colors.blue.shade100,
//                           checkmarkColor: Colors.blue.shade700,
//                           onSelected: (sel) {
//                             setState(() {
//                               sel ? _selectedCategories.add(cat) : _selectedCategories.remove(cat);
//                             });
//                           },
//                         );
//                       }).toList(),
//                     ),
//                     if (_selectedCategories.isEmpty)
//                       const Padding(padding: EdgeInsets.only(top: 8), child: Text("Select at least one category", style: TextStyle(color: Colors.red))),
//                     const SizedBox(height: 16),
//                     _buildField("GST Number *", _gstCtrl, validator: (v) => v!.length != 15 ? "Enter valid 15-digit GSTIN" : null),
//                     _buildField("PAN Number *", _panCtrl, validator: (v) => v!.length != 10 ? "Enter valid 10-digit PAN" : null),
//                     const SizedBox(height: 20),
//                     Row(
//                       children: [
//                         Checkbox(value: _agreedToTerms, onChanged: (v) => setState(() => _agreedToTerms = v!)),
//                         const Expanded(child: Text("I agree to the Terms & Conditions and Privacy Policy *", style: TextStyle(fontSize: 14))),
//                       ],
//                     ),
//                   ],
//                 ],
//               ),
//             ),
//           ),

//           // Bottom Fixed Bar
//           Container(
//             padding: const EdgeInsets.all(24),
//             decoration: BoxDecoration(
//               color: Colors.white,
//               boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.1), blurRadius: 10)],
//             ),
//             child: Column(
//               children: [
//                 SizedBox(
//                   width: double.infinity,
//                   height: 56,
//                   child: ElevatedButton(
//                     onPressed: _isSubmitting ? null : _nextStep,
//                     style: ElevatedButton.styleFrom(
//                       backgroundColor: Colors.blue.shade700,
//                       shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
//                       elevation: 3,
//                     ),
//                     child: _isSubmitting
//                         ? const CircularProgressIndicator(color: Colors.white)
//                         : Text(
//                             _currentStep == 2 ? "Submit Registration" : "Next",
//                             style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.white),
//                           ),
//                   ),
//                 ),
//                 const SizedBox(height: 20),
//                 Center(
//                   child: Text.rich(
//                     TextSpan(
//                       text: "Already have an account? ",
//                       style: TextStyle(color: Colors.grey.shade600, fontSize: 15),
//                       children: [
//                         WidgetSpan(
//                           child: GestureDetector(
//                             onTap: () => Navigator.pushReplacementNamed(context, '/retailer_login'),
//                             child: Text(
//                               "Log In",
//                               style: TextStyle(color: Colors.blue.shade700, fontWeight: FontWeight.bold, fontSize: 15, decoration: TextDecoration.underline),
//                             ),
//                           ),
//                         ),
//                       ],
//                     ),
//                   ),
//                 ),
//               ],
//             ),
//           ),
//         ],
//       ),
//     );
//   }

//   Widget _buildField(String label, TextEditingController controller, {TextInputType? keyboardType, bool obscure = false, String? Function(String?)? validator}) {
//     return Padding(
//       padding: const EdgeInsets.only(bottom: 16),
//       child: TextFormField(
//         controller: controller,
//         keyboardType: keyboardType,
//         obscureText: obscure,
//         enabled: !_isSubmitting,
//         decoration: InputDecoration(
//           labelText: label,
//           filled: true,
//           fillColor: const Color(0xFFF9FAFB),
//           border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: Colors.grey.shade300)),
//           enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: Colors.grey.shade300)),
//         ),
//         validator: validator,
//       ),
//     );
//   }

//   @override
//   void dispose() {
//     _shopNameCtrl.dispose();
//     _address1Ctrl.dispose();
//     _address2Ctrl.dispose();
//     _cityCtrl.dispose();
//     _pincodeCtrl.dispose();
//     _fullNameCtrl.dispose();
//     _emailCtrl.dispose();
//     _phoneCtrl.dispose();
//     _passwordCtrl.dispose();
//     _confirmPasswordCtrl.dispose();
//     _gstCtrl.dispose();
//     _panCtrl.dispose();
//     super.dispose();
//   }
// }













// lib/screens/retailer_register_page.dart

import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

class RetailerRegisterPage extends StatefulWidget {
  const RetailerRegisterPage({super.key});

  @override
  State<RetailerRegisterPage> createState() => _RetailerRegisterPageState();
}

class _RetailerRegisterPageState extends State<RetailerRegisterPage> {
  final _formKey = GlobalKey<FormState>();
  int _currentStep = 0;
  bool _isSubmitting = false;

  // Controllers
  final _shopNameCtrl = TextEditingController();
  final _address1Ctrl = TextEditingController();
  final _address2Ctrl = TextEditingController();
  final _cityCtrl = TextEditingController();
  final _pincodeCtrl = TextEditingController();
  String? _selectedState;

  final _fullNameCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _passwordCtrl = TextEditingController();
  final _confirmPasswordCtrl = TextEditingController();

  String? _businessType;
  final List<String> _selectedCategories = [];
  final _gstCtrl = TextEditingController();
  final _panCtrl = TextEditingController();
  bool _agreedToTerms = false;

  final List<String> indianStates = [
    "Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Gujarat", "Uttar Pradesh",
    "West Bengal", "Rajasthan", "Andhra Pradesh", "Telangana", "Kerala", "Punjab",
    "Haryana", "Bihar", "Odisha", "Jharkhand", "Chhattisgarh", "Uttarakhand"
  ];

  final List<String> categories = [
    "Electronics", "Clothing", "Grocery", "Furniture", "Books", "Beauty", "Sports", "Toys", "Stationery"
  ];

  void _nextStep() {
    if (!_formKey.currentState!.validate()) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Please fill all required fields correctly"), backgroundColor: Colors.red),
      );
      return;
    }

    if (_currentStep == 2) {
      if (!_agreedToTerms) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Please agree to Terms & Conditions"), backgroundColor: Colors.red),
        );
        return;
      }
      if (_selectedCategories.isEmpty) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Select at least one product category"), backgroundColor: Colors.red),
        );
        return;
      }
      _submitRegistration();
    } else {
      setState(() => _currentStep++);
    }
  }

  Future<void> _submitRegistration() async {
    if (_isSubmitting) return;
    setState(() => _isSubmitting = true);

    try {
      await Future.delayed(const Duration(seconds: 1)); // Simulate API delay

      final prefs = await SharedPreferences.getInstance();
      final userData = {
        "id": DateTime.now().millisecondsSinceEpoch.toString(),
        "role": "retailer",
        "full_name": _fullNameCtrl.text.trim(),
        "shop_name": _shopNameCtrl.text.trim(),
        "email": _emailCtrl.text.trim(),
        "phone": _phoneCtrl.text.trim(),
        "address": {
          "line1": _address1Ctrl.text.trim(),
          "line2": _address2Ctrl.text.trim(),
          "city": _cityCtrl.text.trim(),
          "state": _selectedState,
          "pincode": _pincodeCtrl.text.trim(),
        },
        "gst_number": _gstCtrl.text.trim(),
        "pan_number": _panCtrl.text.trim(),
        "business_type": _businessType,
        "categories": _selectedCategories,
        "registered_at": DateTime.now().toIso8601String(),
      };

      await prefs.setString('user_data', jsonEncode(userData));

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text("Registration Successful! Welcome to MarketConnect"),
          backgroundColor: Colors.green,
        ),
      );

      Navigator.pushNamedAndRemoveUntil(context, '/all_wholesalers', (route) => false);
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Error: $e"), backgroundColor: Colors.red),
      );
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      appBar: AppBar(
        backgroundColor: Colors.white,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: Colors.black),
          onPressed: () => Navigator.pop(context),
        ),
        title: const Text("Create Retailer Account", style: TextStyle(color: Colors.black, fontWeight: FontWeight.bold)),
      ),
      body: Column(
        children: [
          // Progress Dots
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 20),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: List.generate(3, (i) {
                bool active = i <= _currentStep;
                return Row(
                  children: [
                    CircleAvatar(
                      radius: 16,
                      backgroundColor: active ? Colors.blue.shade700 : Colors.grey.shade300,
                      child: active && i < _currentStep
                          ? const Icon(Icons.check, color: Colors.white, size: 18)
                          : Text("${i + 1}", style: TextStyle(color: active ? Colors.white : Colors.black, fontWeight: FontWeight.bold)),
                    ),
                    if (i < 2)
                      Container(width: 60, height: 4, color: i < _currentStep ? Colors.blue.shade700 : Colors.grey.shade300),
                  ],
                );
              }),
            ),
          ),

          // Form
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Form(
                key: _formKey,
                child: Column(
                  children: [
                    if (_currentStep == 0) _buildStoreInfoStep(),
                    if (_currentStep == 1) _buildContactInfoStep(),
                    if (_currentStep == 2) _buildBusinessInfoStep(),
                  ],
                ),
              ),
            ),
          ),

          // Bottom Bar
          Container(
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              color: Colors.white,
              boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.1), blurRadius: 10)],
            ),
            child: Column(
              children: [
                SizedBox(
                  width: double.infinity,
                  height: 56,
                  child: ElevatedButton(
                    onPressed: _isSubmitting ? null : _nextStep,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.blue.shade700,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      elevation: 3,
                    ),
                    child: _isSubmitting
                        ? const CircularProgressIndicator(color: Colors.white)
                        : Text(
                            _currentStep == 2 ? "Submit Registration" : "Next",
                            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Colors.white),
                          ),
                  ),
                ),
                const SizedBox(height: 20),
                Center(
                  child: Text.rich(
                    TextSpan(
                      text: "Already have an account? ",
                      style: TextStyle(color: Colors.grey.shade600, fontSize: 15),
                      children: [
                        WidgetSpan(
                          child: GestureDetector(
                            onTap: () => Navigator.pushReplacementNamed(context, '/retailer_login'),
                            child: Text(
                              "Log In",
                              style: TextStyle(color: Colors.blue.shade700, fontWeight: FontWeight.bold, fontSize: 15, decoration: TextDecoration.underline),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStoreInfoStep() {
    return Column(
      children: [
        _buildField("Shop Name *", _shopNameCtrl, validator: (v) => v!.isEmpty ? "Required" : null),
        _buildField("Address Line 1 *", _address1Ctrl, validator: (v) => v!.isEmpty ? "Required" : null),
        _buildField("Address Line 2 (Optional)", _address2Ctrl),
        Row(
          children: [
            Expanded(child: _buildField("City *", _cityCtrl, validator: (v) => v!.isEmpty ? "Required" : null)),
            const SizedBox(width: 12),
            Expanded(child: _buildField("Pincode *", _pincodeCtrl, keyboardType: TextInputType.number, validator: (v) => v!.length != 6 ? "6 digits" : null)),
          ],
        ),
        const SizedBox(height: 12),
        DropdownButtonFormField<String>(
          value: _selectedState,
          decoration: const InputDecoration(
            labelText: "State *",
            filled: true,
            fillColor: Color(0xFFF9FAFB),
            border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
          ),
          items: indianStates.map((s) => DropdownMenuItem(value: s, child: Text(s))).toList(),
          validator: (v) => v == null ? "Required" : null,
          onChanged: (v) => setState(() => _selectedState = v),
        ),
      ],
    );
  }

  Widget _buildContactInfoStep() {
    return Column(
      children: [
        _buildField("Full Name *", _fullNameCtrl, validator: (v) => v!.trim().split(' ').length < 2 ? "Enter full name" : null),
        _buildField("Email *", _emailCtrl, keyboardType: TextInputType.emailAddress, validator: (v) => !v!.contains("@") || !v.contains(".") ? "Invalid email" : null),
        _buildField("Phone *", _phoneCtrl, keyboardType: TextInputType.phone, validator: (v) => v!.length != 10 ? "10 digits" : null),
        _buildField("Password *", _passwordCtrl, obscure: true, validator: (v) => v!.length < 6 ? "Min 6 characters" : null),
        _buildField("Confirm Password *", _confirmPasswordCtrl, obscure: true, validator: (v) => v != _passwordCtrl.text ? "Passwords do not match" : null),
      ],
    );
  }

  Widget _buildBusinessInfoStep() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        DropdownButtonFormField<String>(
          value: _businessType,
          decoration: const InputDecoration(
            labelText: "Business Type *",
            filled: true,
            fillColor: Color(0xFFF9FAFB),
            border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
          ),
          items: ["Retail", "Wholesale", "Distributor", "Reseller"].map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
          validator: (v) => v == null ? "Required" : null,
          onChanged: (v) => setState(() => _businessType = v),
        ),
        const SizedBox(height: 16),
        const Text("Product Categories You Deal In *", style: TextStyle(fontWeight: FontWeight.w600, fontSize: 16)),
        const SizedBox(height: 12),
        Wrap(
          spacing: 10,
          runSpacing: 10,
          children: categories.map((cat) {
            final selected = _selectedCategories.contains(cat);
            return FilterChip(
              label: Text(cat),
              selected: selected,
              selectedColor: Colors.blue.shade100,
              checkmarkColor: Colors.blue.shade700,
              onSelected: (sel) {
                setState(() {
                  sel ? _selectedCategories.add(cat) : _selectedCategories.remove(cat);
                });
              },
            );
          }).toList(),
        ),
        const SizedBox(height: 16),
        _buildField("GST Number *", _gstCtrl, validator: (v) => v!.length != 15 ? "Enter valid 15-digit GSTIN" : null),
        _buildField("PAN Number *", _panCtrl, validator: (v) => v!.length != 10 ? "Enter valid 10-digit PAN" : null),
        const SizedBox(height: 20),
        Row(
          children: [
            Checkbox(value: _agreedToTerms, onChanged: (v) => setState(() => _agreedToTerms = v!)),
            const Expanded(child: Text("I agree to the Terms & Conditions and Privacy Policy *", style: TextStyle(fontSize: 14))),
          ],
        ),
      ],
    );
  }

  Widget _buildField(String label, TextEditingController controller, {TextInputType? keyboardType, bool obscure = false, String? Function(String?)? validator}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        controller: controller,
        keyboardType: keyboardType,
        obscureText: obscure,
        enabled: !_isSubmitting,
        decoration: InputDecoration(
          labelText: label,
          filled: true,
          fillColor: const Color(0xFFF9FAFB),
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: Colors.grey.shade300)),
          enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: Colors.grey.shade300)),
        ),
        validator: validator,
      ),
    );
  }

  @override
  void dispose() {
    _shopNameCtrl.dispose();
    _address1Ctrl.dispose();
    _address2Ctrl.dispose();
    _cityCtrl.dispose();
    _pincodeCtrl.dispose();
    _fullNameCtrl.dispose();
    _emailCtrl.dispose();
    _phoneCtrl.dispose();
    _passwordCtrl.dispose();
    _confirmPasswordCtrl.dispose();
    _gstCtrl.dispose();
    _panCtrl.dispose();
    super.dispose();
  }
}
