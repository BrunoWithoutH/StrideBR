import json
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def php(code):
    guard = "require 'src/includes/auth.php'; require 'src/config/pg_config.php'; if (!stridebr_is_development() || getenv('STRIDEBR_DB_HOST') !== 'postgres') exit(2); "
    result = subprocess.run(['docker','compose','exec','-T','app','php','-r',guard+code], cwd=ROOT, text=True, capture_output=True)
    if result.returncode: raise RuntimeError(result.stderr or result.stdout or "Fixture command failed")
    return result.stdout.strip()


class Fixture:
    def __enter__(self):
        self.uid = 'mob_' + uuid.uuid4().hex[:12]
        php("$pdo->prepare(\"INSERT INTO usuarios (idusuario,nomeusuario,nome_exibicao,emailusuario,senhausuario,username,statususuario,onboarding_concluido,termos_versao,privacidade_versao) VALUES (:id,'Mobile fixture','Mobile fixture',:email,:password,:id,'Ativo',TRUE,:terms,:privacy)\")->execute(['id'=>'"+self.uid+"','email'=>'"+self.uid+"@alpha-test.invalid','password'=>stridebr_password_hash('Mobile-fixture-2026!'),'terms'=>stridebr_terms_version(),'privacy'=>stridebr_privacy_version()]);")
        self.activity = php("require 'src/function/atividade_modelo.php'; $model=$pdo->query(\"SELECT mm.idmodelo FROM modelos_modalidade mm JOIN modalidades m ON m.idmodalidade=mm.idmodalidade WHERE m.slug='corrida' AND mm.ativo ORDER BY mm.padrao DESC LIMIT 1\")->fetchColumn(); echo atividadeSalvarRegistro($pdo,'"+self.uid+"',['idmodelo'=>$model,'titulo'=>'Mobile density fixture','data_inicio'=>'2026-12-01 08:00','status'=>'concluido','visibilidade'=>'privado']);")
        return self

    def login(self, context, remember=False):
        page = context.new_page()
        page.goto('http://localhost:8080/login.php',wait_until='domcontentloaded')
        page.locator('[name=UEmail]').fill(self.uid+'@alpha-test.invalid')
        page.locator('[name=USenha]').fill('Mobile-fixture-2026!')
        page.locator('[name=remember]').set_checked(remember)
        page.locator('button[name=submit]').click()
        page.wait_for_url('**/home.php',wait_until='domcontentloaded')
        return page

    def __exit__(self, *args):
        php("$pdo->prepare('DELETE FROM usuarios WHERE idusuario=?')->execute(['"+self.uid+"']);")
