import 'dart:io';

import 'package:http/http.dart' as http;

/// Service for uploading workout posts to the social feed via the API.
class SocialShareApiService {

  const SocialShareApiService({required this.baseUrl, required this.token});
  final String baseUrl;
  final String token;

  /// Posts a workout to the community feed with an optional photo.
  Future<SocialShareResult> shareWorkout({
    required String workoutSessionId,
    String? caption,
    File? imageFile,
  }) async {
    try {
      final uri = _buildUri('/social/workouts/$workoutSessionId/share');
      final request = http.MultipartRequest('POST', uri);

      request.headers['Authorization'] = 'Bearer $token';

      if (caption != null && caption.trim().isNotEmpty) {
        request.fields['caption'] = caption.trim();
      }

      if (imageFile != null) {
        request.files.add(await http.MultipartFile.fromPath(
          'image',
          imageFile.path,
        ));
      }

      final streamed = await request.send().timeout(const Duration(seconds: 30));
      final response = await http.Response.fromStream(streamed);

      if (response.statusCode == 200) {
        return const SocialShareResult.success();
      }
      return SocialShareResult.error(
        'Erro ao publicar treino (HTTP ${response.statusCode})',
      );
    } on SocketException {
      return const SocialShareResult.error('Sem conexão com a internet.');
    } catch (e) {
      return SocialShareResult.error('Falha inesperada: $e');
    }
  }

  Uri _buildUri(String path) {
    var normalized = baseUrl.trimRight().replaceAll(RegExp(r'/$'), '');
    if (!normalized.endsWith('/api/v1')) normalized = '$normalized/api/v1';
    return Uri.parse('$normalized$path');
  }
}

/// Simple result type to handle API responses without throwing.
class SocialShareResult {

  const SocialShareResult.success()
      : isSuccess = true,
        errorMessage = null;

  const SocialShareResult.error(this.errorMessage) : isSuccess = false;
  final bool isSuccess;
  final String? errorMessage;
}
