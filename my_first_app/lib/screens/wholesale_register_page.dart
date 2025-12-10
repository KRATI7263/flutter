// lib/screens/wholesale_register_page.dart
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';

class WholesaleRegisterPage extends StatefulWidget {
  const WholesaleRegisterPage({super.key});
  @override
  State<WholesaleRegisterPage> createState() => _WholesaleRegisterPageState();
}

class _WholesaleRegisterPageState extends State<WholesaleRegisterPage> {
  int currentStep = 1;
  final PageController _pageController = PageController();

  // FULLY NULL-SAFE & WEB COMPATIBLE FORM DATA
  final Map<String, Map<String, dynamic>> formData = {
    'company': {
      'business_name': '',
      'businessType': '',
      'address_line1': '',
      'address_line2': '',
      'city': '',
      'state': '',
      'pincode': '',
    },
    'contact': {
      'full_name': '',
      'email': '',
      'phone': '',
      'password': '',
      'confirmPassword': '',
    },
    'verification': {
      'gst_number': '',
      'pan_number': '',
      'selectedFile': null as PlatformFile?, // YE SABSE BADA FIX HAI (Web + Mobile dono pe chalega)
      'agreedToTerms': false,
    },
  };

  final Map<String, String> errors = {};

  final List<String> businessTypes = [
    'Private Limited', 'LLP', 'Partnership', 'Sole Proprietorship', 'LLC', 'Corporation'
  ];

  final List<String> states = [
    'Delhi', 'Maharashtra', 'Gujarat', 'Karnataka', 'Tamil Nadu', 'Uttar Pradesh',
    'Rajasthan', 'West Bengal', 'Punjab', 'Haryana', 'Madhya Pradesh', 'Bihar',
    'Andhra Pradesh', 'Telangana', 'Kerala', 'Odisha', 'Assam', 'Jharkhand'
  ];

  String _safeString(dynamic value) => (value ?? '').toString();

  void showToast(String msg, {bool error = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(msg),
        backgroundColor: error ? Colors.red : Colors.green,
        duration: Duration(seconds: error ? 4 : 2),
      ),
    );
  }

  void nextStep() {
    if (validateCurrentStep()) {
      _pageController.nextPage(duration: const Duration(milliseconds: 300), curve: Curves.ease);
      setState(() => currentStep++);
    }
  }

  void prevStep() {
    _pageController.previousPage(duration: const Duration(milliseconds: 300), curve: Curves.ease);
    setState(() => currentStep--);
  }

  bool validateCurrentStep() {
    errors.clear();
    bool isValid = true;

    if (currentStep == 1) {
      final c = formData['company']!;
      if (_safeString(c['business_name']).trim().isEmpty) { errors['business_name'] = 'Required'; isValid = false; }
      if (_safeString(c['businessType']).isEmpty) { errors['businessType'] = 'Required'; isValid = false; }
      if (_safeString(c['address_line1']).trim().isEmpty) { errors['address_line1'] = 'Required'; isValid = false; }
      if (_safeString(c['city']).trim().isEmpty) { errors['city'] = 'Required'; isValid = false; }
      if (_safeString(c['state']).isEmpty) { errors['state'] = 'Required'; isValid = false; }
      if (!RegExp(r'^\d{6}$').hasMatch(_safeString(c['pincode']))) { errors['pincode'] = 'Enter 6-digit pincode'; isValid = false; }
    }

    if (currentStep == 2) {
      final d = formData['contact']!;
      final words = _safeString(d['full_name']).trim().split(' ').where((e) => e.isNotEmpty).length;
      if (words < 2) { errors['full_name'] = 'Enter full name (min 2 words)'; isValid = false; }
      if (!_safeString(d['email']).toLowerCase().endsWith('@gmail.com')) { errors['email'] = 'Only Gmail allowed'; isValid = false; }
      if (!RegExp(r'^\d{10}$').hasMatch(_safeString(d['phone']))) { errors['phone'] = 'Enter 10-digit phone'; isValid = false; }
      if (_safeString(d['password']).length < 6) { errors['password'] = 'Min 6 characters'; isValid = false; }
      if (!RegExp(r'(?=.*?[A-Z])(?=.*?[a-z])(?=.*?[0-9])(?=.*?[!@#\$&*~])').hasMatch(_safeString(d['password']))) {
        errors['password'] = 'Include uppercase, lowercase, number & special char'; isValid = false;
      }
      if (d['password'] != d['confirmPassword']) { errors['confirmPassword'] = 'Passwords do not match'; isValid = false; }
    }

    if (currentStep == 3) {
      final v = formData['verification']!;
      if (!RegExp(r'^\d{2}[A-Z]{5}\d{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$').hasMatch(_safeString(v['gst_number']).toUpperCase())) {
        errors['gst_number'] = 'Invalid GSTIN format'; isValid = false;
      }
      if (!RegExp(r'^[A-Z]{5}\d{4}[A-Z]{1}$').hasMatch(_safeString(v['pan_number']).toUpperCase())) {
        errors['pan_number'] = 'Invalid PAN format'; isValid = false;
      }
      if (v['selectedFile'] == null) { errors['documentFile'] = 'Please upload document'; isValid = false; }
      if (!(v['agreedToTerms'] == true)) { errors['agreedToTerms'] = 'You must agree to terms'; isValid = false; }
    }

    if (!isValid) showToast('Please fix the errors', error: true);
    setState(() {});
    return isValid;
  }

  Future<void> submitForm() async {
    if (!validateCurrentStep()) return;

    showToast('Registering your business...', error: false);

    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('user_role', 'wholesaler');
    await prefs.setString('business_name', formData['company']!['business_name'].toString());

    showToast('Registration Successful! Welcome aboard!', error: false);

    if (mounted) {
      Navigator.pushNamedAndRemoveUntil(context, '/wholesaler_dashboard', (route) => false);
    }
  }

  @override
Widget build(BuildContext context) {
  return Scaffold(
      backgroundColor: const Color(0xFFF7F8FA),
      appBar: AppBar(
        title: const Text('Wholesaler Registration'),
        backgroundColor: Colors.blue[700],
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      body: Column(
        children: [
          // Progress Bar
          Padding(
            padding: const EdgeInsets.all(20),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [1, 2, 3].map((i) => Column(
                children: [
                  CircleAvatar(
                    radius: 22,
                    backgroundColor: currentStep >= i ? Colors.blue[700] : Colors.grey[300],
                    child: Text(i.toString(), style: const TextStyle(color: Colors.white, fontWeight: FontWeight.bold)),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    ['Company', 'Contact', 'Verify'][i - 1],
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: currentStep >= i ? FontWeight.bold : FontWeight.normal,
                      color: currentStep >= i ? Colors.blue[700] : Colors.grey[600],
                    ),
                  ),
                ],
              )).toList(),
            ),
          ),

          // PageView with Steps
          Expanded(
            child: PageView(
              controller: _pageController,
              physics: const NeverScrollableScrollPhysics(),
              children: [_buildStep1(), _buildStep2(), _buildStep3()],
            ),
          ),

          // "Already have an account? Log In" — YE HAI SABSE ZAROORI
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(24),
            color: Colors.white,
            child: Center(
              child: Text.rich(
                TextSpan(
                  text: "Already have an account? ",
                  style: TextStyle(color: Colors.grey.shade600, fontSize: 15),
                  children: [
                    WidgetSpan(
                      child: GestureDetector(
                        onTap: () {
                          Navigator.pushReplacementNamed(context, '/wholesaler_login');
                        },
                        child: Text(
                          "Log In",
                          style: TextStyle(
                            color: Colors.blue.shade700,
                            fontWeight: FontWeight.bold,
                            fontSize: 15,
                            decoration: TextDecoration.underline,
                            decorationColor: Colors.blue.shade700,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
}

  Widget _buildStep1() => _formWrapper([
    _input('business_name', 'Company Name *', formData['company']!['business_name'], (v) => formData['company']!['business_name'] = v),
    _dropdown('businessType', 'Business Type *', formData['company']!['businessType'], businessTypes, (v) => formData['company']!['businessType'] = v),
    _input('address_line1', 'Address Line 1 *', formData['company']!['address_line1'], (v) => formData['company']!['address_line1'] = v),
    _input('address_line2', 'Address Line 2 (Optional)', formData['company']!['address_line2'], (v) => formData['company']!['address_line2'] = v),
    Row(children: [
      Expanded(child: _input('city', 'City *', formData['company']!['city'], (v) => formData['company']!['city'] = v)),
      const SizedBox(width: 12),
      Expanded(child: _dropdown('state', 'State *', formData['company']!['state'], states, (v) => formData['company']!['state'] = v)),
      const SizedBox(width: 12),
      Expanded(child: _input('pincode', 'Pincode *', formData['company']!['pincode'], (v) => formData['company']!['pincode'] = v, keyboard: TextInputType.number)),
    ]),
    _buttonRow(hasPrev: false, onNext: nextStep),
  ]);

  Widget _buildStep2() => _formWrapper([
    _input('full_name', 'Full Name *', formData['contact']!['full_name'], (v) => formData['contact']!['full_name'] = v),
    _input('email', 'Email (Gmail only) *', formData['contact']!['email'], (v) => formData['contact']!['email'] = v, keyboard: TextInputType.emailAddress),
    _input('phone', 'Phone Number *', formData['contact']!['phone'], (v) => formData['contact']!['phone'] = v, keyboard: TextInputType.phone),
    Row(children: [
      Expanded(child: _password('password', 'Password *', formData['contact']!['password'], (v) => formData['contact']!['password'] = v)),
      const SizedBox(width: 12),
      Expanded(child: _password('confirmPassword', 'Confirm Password *', formData['contact']!['confirmPassword'], (v) => formData['contact']!['confirmPassword'] = v)),
    ]),
    _buttonRow(hasPrev: true, onNext: nextStep),
  ]);

  Widget _buildStep3() => _formWrapper([
    _input('gst_number', 'GSTIN *', formData['verification']!['gst_number'], (v) => formData['verification']!['gst_number'] = v.toUpperCase()),
    _input('pan_number', 'PAN Number *', formData['verification']!['pan_number'], (v) => formData['verification']!['pan_number'] = v.toUpperCase()),
    _fileUpload(),
    const SizedBox(height: 16),
    Row(children: [
      Checkbox(
        value: formData['verification']!['agreedToTerms'] as bool,
        onChanged: (v) => setState(() => formData['verification']!['agreedToTerms'] = v ?? false),
      ),
      const Expanded(child: Text('I agree to the Terms & Conditions *', style: TextStyle(fontSize: 14))),
    ]),
    if (errors['agreedToTerms'] != null)
      Padding(padding: const EdgeInsets.only(left: 16), child: Text(errors['agreedToTerms']!, style: const TextStyle(color: Colors.red))),
    _buttonRow(hasPrev: true, onNext: submitForm, nextLabel: 'Register Now'),
  ]);

  Widget _formWrapper(List<Widget> children) => SingleChildScrollView(
    padding: const EdgeInsets.all(20),
    child: Column(children: children.map((w) => Padding(padding: const EdgeInsets.only(bottom: 16), child: w)).toList()),
  );

  Widget _input(String key, String label, dynamic value, Function(String) onChange, {TextInputType? keyboard}) {
    return TextFormField(
      initialValue: _safeString(value),
      keyboardType: keyboard,
      decoration: InputDecoration(
        labelText: label,
        errorText: errors[key],
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
        filled: true,
        fillColor: Colors.grey[50],
      ),
      onChanged: (v) {
        setState(() {
          onChange(v);
          errors.remove(key);
        });
      },
    );
  }

  Widget _dropdown(String key, String label, dynamic value, List<String> items, Function(String) onChange) {
    return DropdownButtonFormField<String>(
      value: _safeString(value).isEmpty ? null : _safeString(value),
      decoration: InputDecoration(
        labelText: label,
        errorText: errors[key],
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
        filled: true,
        fillColor: Colors.grey[50],
      ),
      items: items.map((e) => DropdownMenuItem(value: e, child: Text(e))).toList(),
      onChanged: (v) => v != null ? setState(() => onChange(v)) : null,
    );
  }

  Widget _password(String key, String label, dynamic value, Function(String) onChange) {
    bool show = false;
    return StatefulBuilder(builder: (_, setLocal) {
      return TextFormField(
        initialValue: _safeString(value),
        obscureText: !show,
        decoration: InputDecoration(
          labelText: label,
          errorText: errors[key],
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
          filled: true,
          fillColor: Colors.grey[50],
          suffixIcon: IconButton(
            icon: Icon(show ? Icons.visibility_off : Icons.visibility),
            onPressed: () => setLocal(() => show = !show),
          ),
        ),
        onChanged: (v) {
          setState(() {
            onChange(v);
            errors.remove(key);
          });
        },
      );
    });
  }

  // 100% WORKING FILE UPLOAD (WEB + MOBILE)
  Widget _fileUpload() {
    final PlatformFile? file = formData['verification']!['selectedFile'] as PlatformFile?;

    return InkWell(
      onTap: () async {
        try {
          FilePickerResult? result = await FilePicker.platform.pickFiles(
            type: FileType.custom,
            allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png'],
            allowMultiple: false,
          );

          if (result != null && result.files.isNotEmpty) {
            setState(() {
              formData['verification']!['selectedFile'] = result.files.first;
              errors.remove('documentFile');
            });
            showToast("Selected: ${result.files.first.name}", error: false);
          }
        } catch (e) {
          showToast("Upload failed: $e", error: true);
        }
      },
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(32),
        decoration: BoxDecoration(
          border: Border.all(color: errors['documentFile'] != null ? Colors.red : Colors.blue[700]!, width: 2.5),
          borderRadius: BorderRadius.circular(16),
          color: Colors.blue[50],
        ),
        child: Column(
          children: [
            Icon(Icons.cloud_upload_outlined, size: 70, color: Colors.blue[700]),
            const SizedBox(height: 16),
            Text(
              file != null ? file.name : "Tap to upload GST Certificate / License\n(PDF, JPG, PNG)",
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 16, color: Colors.blue[800], fontWeight: FontWeight.w600),
            ),
            if (errors['documentFile'] != null)
              Padding(padding: const EdgeInsets.only(top: 8), child: Text(errors['documentFile']!, style: const TextStyle(color: Colors.red, fontWeight: FontWeight.bold))),
          ],
        ),
      ),
    );
  }

  Widget _buttonRow({required bool hasPrev, required VoidCallback? onNext, String nextLabel = 'Next'}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 20),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          if (hasPrev) OutlinedButton(onPressed: prevStep, child: const Text('Previous', style: TextStyle(fontSize: 16))),
          ElevatedButton(
            onPressed: onNext,
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.blue[700],
              padding: const EdgeInsets.symmetric(horizontal: 40, vertical: 16),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            ),
            child: Text(nextLabel, style: const TextStyle(fontSize: 16, color: Colors.white)),
          ),
        ],
      ),
    );
  }




  @override
  void dispose() {
    _pageController.dispose();
    super.dispose();
  }
}

