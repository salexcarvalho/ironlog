import 'dart:ffi';
import 'dart:io';

import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:ironlog/shared/database/app_database.dart';
import 'package:sqlite3/open.dart';

/// Banco Drift em memória para os testes da camada de dados.
///
/// Em runtime o app carrega o SQLite via `sqlite3_flutter_libs`, mas
/// `flutter test` roda na VM do Dart e depende da biblioteca do sistema. Muitas
/// distribuições instalam só `libsqlite3.so.0` (o runtime) e não
/// `libsqlite3.so` (o link de desenvolvimento), que é o nome que o loader
/// procura por padrão — daí o override abaixo.
bool _loaderConfigured = false;

void _configureSqliteLoader() {
  if (_loaderConfigured || !Platform.isLinux) return;
  _loaderConfigured = true;

  open.overrideFor(OperatingSystem.linux, () {
    for (final candidate in const [
      'libsqlite3.so',
      'libsqlite3.so.0',
      '/usr/lib/x86_64-linux-gnu/libsqlite3.so.0',
    ]) {
      try {
        return DynamicLibrary.open(candidate);
      } on ArgumentError {
        continue;
      }
    }
    // Deixa o erro original aparecer se nenhum nome resolver.
    return DynamicLibrary.open('libsqlite3.so');
  });
}

/// Cria um banco novo e isolado, já com o schema aplicado.
///
/// Cada teste recebe o seu: um banco compartilhado faria a ordem de execução
/// influenciar o resultado, que é exatamente o problema que a suíte da API
/// tinha.
AppDatabase createTestDatabase() {
  _configureSqliteLoader();
  return AppDatabase.connect(DatabaseConnection(NativeDatabase.memory()));
}
