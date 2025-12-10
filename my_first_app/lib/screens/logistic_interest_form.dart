// lib/screens/logistic_interest_form.dart
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../services/api_service.dart'; // Tumhara API service

class LogisticInterestForm extends StatefulWidget {
  const LogisticInterestForm({super.key});
  @override
  State<LogisticInterestForm> createState() => _LogisticInterestFormState();
}

class _LogisticInterestFormState extends State<LogisticInterestForm> {
  final _formKey = GlobalKey<FormState>();

  // Form Data
  String fullName = '';
  String email = '';
  String phone = '';
  String licenseNumber = '';
  String vehicleName = '';
  String vehicleNumber = '';
  String description = '';
  String documentType = '';
  PlatformFile? documentFile;
  bool agreedToTerms = false;

  // Errors
  final Map<String, String> errors = {};

  final List<Map<String, String>> documentTypes = [
    {'value': '', 'label': 'Select Document Type'},
    {'value': 'RC', 'label': 'Registration Certificate (RC)'},
    {'value': 'SECONDARY_LICENSE', 'label': 'Secondary ID/License'},
    {'value': 'OTHER', 'label': 'Other'},
  ];

  void showToast(String msg, {bool error = false}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), backgroundColor: error ? Colors.red : Colors.green),
    );
  }

  String? validateField(String field, String? value, {PlatformFile? file}) {
    final val = value?.trim() ?? '';
    final words = val.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).toList();

    switch (field) {
      case 'full_name':
        if (val.isEmpty) return 'Full Name is required';
        if (words.length < 2) return 'Enter at least 2 words';
        if (words.length > 3) return 'Maximum 3 words allowed';
        break;

      case 'email':
        if (val.isEmpty) return 'Email is required';
        if (!val.endsWith('@gmail.com')) return 'Only Gmail allowed';
        break;

      case 'phone':
        if (val.isEmpty) return 'Phone is required';
        if (!RegExp(r'^\d{10}$').hasMatch(val)) return 'Enter 10-digit number';
        break;

      case 'license_number':
        if (val.isEmpty) return 'License number required';
        if (!RegExp(r'^[A-Z]{2}[\s-]?\d{2}[\s-]?\d{9,11}$', caseSensitive: false).hasMatch(val))
          return 'Invalid License (e.g. MP-13-20110012345)';
        break;

      case 'vehicle_name':
        if (val.isEmpty) return 'Vehicle name required';
        if (words.length < 2) return 'Enter at least 2 words';
        if (words.length > 5) return 'Maximum 5 words';
        break;

      case 'vehicle_number':
        if (val.isEmpty) return 'Vehicle number required';
        if (!RegExp(r'^[A-Z]{2}\d{2}[A-Z]{0,2}\d{1,4}$').hasMatch(val.toUpperCase()))
          return 'Invalid format (e.g. MP09AB1234)';
        break;

      case 'document_type':
        if (val.isEmpty) return 'Please select document type';
        break;

      case 'documentFile':
        if (file == null) return 'Document upload required';
        break;

      case 'agreedToTerms':
        if (!agreedToTerms) return 'You must agree to Terms';
        break;
    }
    return null;
  }

  Future<void> submitForm() async {
    errors.clear();

    final fields = {
      'full_name': fullName,
      'email': email,
      'phone': phone,
      'license_number': licenseNumber,
      'vehicle_name': vehicleName,
      'vehicle_number': vehicleNumber,
      'document_type': documentType,
    };

    bool isValid = true;
    fields.forEach((key, value) {
      final error = validateField(key, value);
      if (error != null) {
        errors[key] = error;
        isValid = false;
      }
    });

    final docError = validateField('documentFile', null, file: documentFile);
    final termsError = validateField('agreedToTerms', null);

    if (docError != null) {
      errors['documentFile'] = docError;
      isValid = false;
    }
    if (termsError != null) {
      errors['agreedToTerms'] = termsError;
      isValid = false;
    }

    if (!isValid) {
      showToast("Please fix the errors", error: true);
      setState(() {});
      return;
    }

    try {
      // API Call
      await ApiService().submitDriverInterest(
        fullName: fullName,
        email: email,
        phone: phone,
        licenseNumber: licenseNumber,
        vehicleName: vehicleName,
        vehicleNumber: vehicleNumber,
        description: description,
        documentType: documentType,
        documentFile: documentFile!,
      );

      showToast("Interest submitted successfully! We'll contact you soon.", error: false);

      // Reset Form
      setState(() {
        fullName = email = phone = licenseNumber = vehicleName = vehicleNumber = description = documentType = '';
        documentFile = null;
        agreedToTerms = false;
        errors.clear();
      });
    } catch (e) {
      showToast("Submission failed: ${e.toString()}", error: true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F8FA),
      appBar: AppBar(
        title: const Text("Logistic Partner Interest"),
        backgroundColor: Colors.blue[700],
        foregroundColor: Colors.white,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            const Text(
              "Express Interest to become a Logistic Partner",
              style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            const Text(
              "Submit your details and we will reach out to you for onboarding.",
              style: TextStyle(color: Colors.grey),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 24),

            // Main Card
            Card(
              elevation: 8,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text("Personal Information", style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 16),
                      _buildTextField("Full Name", fullName, (v) => fullName = v, error: errors['full_name']),
                      _buildTextField("Email (Gmail only)", email, (v) => email = v, keyboard: TextInputType.emailAddress, error: errors['email']),
                      Row(children: [
                        Expanded(child: _buildTextField("Phone", phone, (v) => phone = v, keyboard: TextInputType.phone, error: errors['phone'])),
                        const SizedBox(width: 12),
                        Expanded(child: _buildTextField("License Number", licenseNumber, (v) => licenseNumber = v, error: errors['license_number'])),
                      ]),

                      const SizedBox(height: 24),
                      const Text("Vehicle Information", style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                      const SizedBox(height: 16),
                      _buildTextField("Vehicle Name (e.g. Tata Ace)", vehicleName, (v) => vehicleName = v, error: errors['vehicle_name']),
                      _buildTextField("Vehicle Number", vehicleNumber, (v) => setState(() => vehicleNumber = v.toUpperCase()), error: errors['vehicle_number']),
                      _buildTextField("Description (Optional)", description, (v) => description = v, maxLines: 3),

                      const SizedBox(height: 24),
                      const Text("Document Verification", style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                      const Text("Upload RC or License for verification", style: TextStyle(color: Colors.grey)),

                      const SizedBox(height: 16),
                      Row(children: [
                        Expanded(
                          child: DropdownButtonFormField<String>(
                            value: documentType.isEmpty ? null : documentType,
                            decoration: InputDecoration(
                              labelText: "Document Type",
                              errorText: errors['document_type'],
                              border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                            ),
                            items: documentTypes.map((e) => DropdownMenuItem(value: e['value'], child: Text(e['label']!))).toList(),
                            onChanged: (v) => setState(() => documentType = v ?? ''),
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(child: _fileUploadWidget()),
                      ]),

                      const SizedBox(height: 16),
                      Row(children: [
                        Checkbox(value: agreedToTerms, onChanged: (v) => setState(() => agreedToTerms = v ?? false)),
                        const Expanded(child: Text("I agree to the Terms and Conditions")),
                      ]),
                      if (errors['agreedToTerms'] != null)
                        Padding(padding: const EdgeInsets.only(left: 16), child: Text(errors['agreedToTerms']!, style: const TextStyle(color: Colors.red))),

                      const SizedBox(height: 24),
                      Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
                        OutlinedButton(onPressed: () => setState(() => documentFile = null), child: const Text("Cancel")),
                        ElevatedButton(
                          onPressed: submitForm,
                          style: ElevatedButton.styleFrom(backgroundColor: Colors.blue[700], padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 16)),
                          child: const Text("Express Interest", style: TextStyle(fontSize: 16)),
                        ),
                      ]),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildTextField(String label, String value, Function(String) onChanged, {TextInputType? keyboard, int? maxLines = 1, String? error}) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: TextFormField(
        initialValue: value,
        keyboardType: keyboard,
        maxLines: maxLines,
        decoration: InputDecoration(
          labelText: label,
          errorText: error,
          border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
          filled: true,
          fillColor: Colors.grey[50],
        ),
        onChanged: (v) {
          onChanged(v);
          setState(() => errors.remove(label.split(' ').first.toLowerCase()));
        },
      ),
    );
  }

  Widget _fileUploadWidget() {
    return InkWell(
      onTap: () async {
        final result = await FilePicker.platform.pickFiles(
          type: FileType.custom,
          allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png'],
        );
        if (result != null && result.files.isNotEmpty) {
          setState(() {
            documentFile = result.files.first;
            errors.remove('documentFile');
          });
        }
      },
      child: Container(
        padding: const EdgeInsets.all(24),
        decoration: BoxDecoration(
          border: Border.all(color: errors['documentFile'] != null ? Colors.red : Colors.grey[400]!, width: 2, style: BorderStyle.solid),
          borderRadius: BorderRadius.circular(12),
          color: Colors.grey[50],
        ),
        child: Column(
          children: [
            const Icon(Icons.cloud_upload, size: 48, color: Colors.blue),
            const SizedBox(height: 12),
            Text(documentFile?.name ?? "Upload Document\n(PDF, JPG, PNG)", textAlign: TextAlign.center),
            if (errors['documentFile'] != null)
              Text(errors['documentFile']!, style: const TextStyle(color: Colors.red)),
          ],
        ),
      ),
    );
  }
}