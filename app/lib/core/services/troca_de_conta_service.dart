import '../../shared/database/app_database.dart' as db;
import '../utils/local_storage.dart';

/// Impede que os dados de uma conta apareçam — e subam — na conta seguinte.
///
/// O `_logout()` do app limpa a sessão guardada e o provider de autenticação, e
/// não toca no banco local. Quem entrasse em seguida no mesmo aparelho
/// encontrava o histórico, a sequência, o nível e as conquistas de quem saiu.
///
/// Enquanto nada era enviado para a nuvem isso já era exibição indevida de dado
/// pessoal. Com o envio ligado ficou pior: no primeiro treino da segunda
/// pessoa, o backup sobe **os treinos da primeira** para a conta dela, porque
/// as sessões antigas continuam marcadas como pendentes.
///
/// A decisão de limpar não olha para o `authUserId`: essa chave é apagada no
/// logout, e é exatamente depois do logout que precisamos saber de quem era o
/// que ficou. Por isso existe uma chave própria, que sobrevive a ele.
class TrocaDeContaService {
  TrocaDeContaService(this._db);

  final db.AppDatabase _db;

  /// Chamar ao entrar, antes de restaurar da nuvem. Diz se limpou.
  ///
  /// Sem dono anterior registrado, nada é apagado: é o caso de quem usou o app
  /// offline e só então criou a conta — o histórico é dessa mesma pessoa, e
  /// apagá-lo seria destruir o que ela acabou de fazer.
  Future<bool> aoEntrar(String userId) async {
    if (userId.isEmpty) return false;

    final dono = LocalStorage.getString(StorageKeys.localDataOwnerId);
    final trocou = dono != null && dono.isNotEmpty && dono != userId;

    if (trocou) {
      await _db.limparDadosDoUsuario();
    }

    await LocalStorage.setString(StorageKeys.localDataOwnerId, userId);
    return trocou;
  }
}
