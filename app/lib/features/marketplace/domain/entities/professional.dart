/// Entidades do marketplace de consultorias.
///
/// A feature não tinha camada de domínio: as telas liam `Map<String, dynamic>`
/// cru vindo do `jsonDecode`, com as chaves da API espalhadas por widgets
/// (`item['rating_avg']`, `item['session_price_brl']`). Renomear um campo na
/// API só apareceria como um campo vazio na tela.
library;

class Professional {
  const Professional({
    required this.id,
    required this.userId,
    required this.displayName,
    this.headline,
    this.bio,
    this.specialties = const [],
    this.serviceModes = const [],
    this.city,
    this.state,
    this.yearsExperience,
    this.sessionPriceBrl,
    this.contactUrl,
    this.ratingAvg = 0,
    this.ratingCount = 0,
    this.isActive = true,
    this.userName,
    this.userAvatarUrl,
  });

  factory Professional.fromApi(Map<String, dynamic> json) {
    final user = json['user'];
    return Professional(
      id: _texto(json['id']),
      userId: _texto(json['user_id']),
      displayName: _texto(json['display_name'], padrao: 'Profissional'),
      headline: _textoOuNulo(json['headline']),
      bio: _textoOuNulo(json['bio']),
      specialties: _lista(json['specialties']),
      serviceModes: _lista(json['service_modes']),
      city: _textoOuNulo(json['city']),
      state: _textoOuNulo(json['state']),
      yearsExperience: _inteiroOuNulo(json['years_experience']),
      sessionPriceBrl: _decimalOuNulo(json['session_price_brl']),
      contactUrl: _textoOuNulo(json['contact_url']),
      ratingAvg: _decimalOuNulo(json['rating_avg']) ?? 0,
      ratingCount: _inteiroOuNulo(json['rating_count']) ?? 0,
      isActive: json['is_active'] != false,
      userName: user is Map ? _textoOuNulo(user['name']) : null,
      userAvatarUrl: user is Map ? _textoOuNulo(user['avatar_url']) : null,
    );
  }

  final String id;
  final String userId;
  final String displayName;
  final String? headline;
  final String? bio;
  final List<String> specialties;
  final List<String> serviceModes;
  final String? city;
  final String? state;
  final int? yearsExperience;
  final double? sessionPriceBrl;
  final String? contactUrl;
  final double ratingAvg;
  final int ratingCount;
  final bool isActive;
  final String? userName;
  final String? userAvatarUrl;

  /// `"São Paulo, SP"`, `"São Paulo"` ou vazio — sem vírgula solta.
  String get location {
    final partes = [city, state].where((p) => p != null && p.isNotEmpty).cast<String>();
    return partes.join(', ');
  }

  /// Só faz sentido exibir estrelas quando alguém já avaliou.
  bool get hasRating => ratingCount > 0;
}

class ProfessionalReview {
  const ProfessionalReview({
    required this.id,
    required this.rating,
    this.comment,
    this.authorName,
    this.authorAvatarUrl,
    required this.createdAt,
  });

  factory ProfessionalReview.fromApi(Map<String, dynamic> json) {
    final autor = json['author'];
    return ProfessionalReview(
      id: _texto(json['id']),
      rating: _inteiroOuNulo(json['rating']) ?? 0,
      comment: _textoOuNulo(json['comment']),
      authorName: autor is Map ? _textoOuNulo(autor['name']) : null,
      authorAvatarUrl: autor is Map ? _textoOuNulo(autor['avatar_url']) : null,
      createdAt: DateTime.tryParse(_texto(json['created_at'])) ?? DateTime.fromMillisecondsSinceEpoch(0),
    );
  }

  final String id;
  final int rating;
  final String? comment;
  final String? authorName;
  final String? authorAvatarUrl;
  final DateTime createdAt;
}

class ReviewPage {
  const ReviewPage({
    required this.items,
    required this.total,
    required this.ratingAvg,
    required this.ratingCount,
  });

  factory ReviewPage.fromApi(Map<String, dynamic> json) {
    final itens = json['items'];
    return ReviewPage(
      items: itens is List
          ? itens.whereType<Map>().map((e) => ProfessionalReview.fromApi(e.cast<String, dynamic>())).toList()
          : const [],
      total: _inteiroOuNulo(json['total']) ?? 0,
      ratingAvg: _decimalOuNulo(json['rating_avg']) ?? 0,
      ratingCount: _inteiroOuNulo(json['rating_count']) ?? 0,
    );
  }

  final List<ProfessionalReview> items;
  final int total;
  final double ratingAvg;
  final int ratingCount;
}

// ── Conversores tolerantes ──
//
// A API é a mesma equipe, mas o JSON entrega int onde o campo é double e
// omite o que é nulo. Estourar aqui derrubaria a vitrine inteira por causa de
// um campo.

String _texto(Object? valor, {String padrao = ''}) {
  if (valor == null) return padrao;
  final texto = valor.toString().trim();
  return texto.isEmpty ? padrao : texto;
}

String? _textoOuNulo(Object? valor) {
  final texto = _texto(valor);
  return texto.isEmpty ? null : texto;
}

List<String> _lista(Object? valor) {
  if (valor is! List) return const [];
  return valor.map((e) => _texto(e)).where((e) => e.isNotEmpty).toList();
}

int? _inteiroOuNulo(Object? valor) {
  if (valor is int) return valor;
  if (valor is num) return valor.toInt();
  if (valor is String) return int.tryParse(valor.trim());
  return null;
}

double? _decimalOuNulo(Object? valor) {
  if (valor is double) return valor;
  if (valor is num) return valor.toDouble();
  if (valor is String) return double.tryParse(valor.trim());
  return null;
}
