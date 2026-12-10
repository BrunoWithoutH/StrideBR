<?php
declare(strict_types=1);
require_once __DIR__ . '/http_response.php';

function stridebr_validate_web_session(PDO $pdo): void
{
    if (!empty($_SESSION['PersistentDevice']) && !stridebr_persistent_valid_session($pdo)) { stridebr_destroy_session(); stridebr_session_response(sessionInvalid: true); }

    if (function_exists('stridebr_is_logged_in') && stridebr_is_logged_in()) {
        $currentPath = (string) (parse_url((string) ($_SERVER['REQUEST_URI'] ?? '/'), PHP_URL_PATH) ?: '/');
        $legalAllowed = in_array($currentPath, ['/accept-legal.php', '/function/logout.php', '/pages/legal/terms.php', '/pages/legal/privacy.php', '/pages/legal/cookies.php'], true);
        if (!$legalAllowed && empty($_SESSION['OwnerImpersonation']) && !empty($_SESSION['LegalPending'])) {
            stridebr_session_response('legal_required');
        }

        $guardTtl = max(0, min(300, (int) (getenv('STRIDEBR_SESSION_GUARD_TTL') ?: 60)));
        $guardCheckedAt = (int) ($_SESSION['SessionGuardCheckedAt'] ?? 0);
        $guardDue = $guardTtl === 0 || $guardCheckedAt === 0 || (time() - $guardCheckedAt) >= $guardTtl;

        if ($guardDue) {
            $guardStartedAt = microtime(true);
            try {
                $guard = $pdo->prepare("SELECT statususuario, sessao_versao, papelusuario, COALESCE(NULLIF(nome_exibicao, ''), nomeusuario) AS nome_exibicao, username, emailusuario, fotousuario, onboarding_concluido, termos_versao, privacidade_versao FROM usuarios WHERE idusuario = :id LIMIT 1");
                $guard->execute([':id' => (string) $_SESSION['IdUsuario']]);
                $sessionUser = $guard->fetch();
                $sessionVersion = (int) ($_SESSION['SessaoVersao'] ?? 1);
                if (!$sessionUser || $sessionUser['statususuario'] !== 'Ativo' || (int) $sessionUser['sessao_versao'] !== $sessionVersion) {
                    stridebr_destroy_session();
                    stridebr_session_response(sessionInvalid: true);
                }
                $_SESSION['NomeExibicao'] = $sessionUser['nome_exibicao'];
                $_SESSION['Username'] = $sessionUser['username'] ?? null;
                $_SESSION['PapelUsuario'] = $sessionUser['papelusuario'] ?? 'user';
                $_SESSION['EmailUsuario'] = $sessionUser['emailusuario'];
                $_SESSION['FotoUsuario'] = $sessionUser['fotousuario'] ?: null;
                $_SESSION['OnboardingConcluido'] = stridebr_db_bool($sessionUser['onboarding_concluido'] ?? false);
                if (!stridebr_session_register($pdo, (string) $_SESSION['IdUsuario'])) {
                    stridebr_destroy_session();
                    stridebr_session_response(sessionInvalid: true);
                }
                $_SESSION['SessionGuardCheckedAt'] = time();

                if (!$legalAllowed && empty($_SESSION['OwnerImpersonation']) && stridebr_feature_enabled($pdo, 'legal.reaccept.required', false)) {
                    $termsOutdated = (string) ($sessionUser['termos_versao'] ?? '') !== stridebr_terms_version();
                    $privacyOutdated = (string) ($sessionUser['privacidade_versao'] ?? '') !== stridebr_privacy_version();
                    if ($termsOutdated || $privacyOutdated) {
                        $_SESSION['LegalPending'] = true;
                        stridebr_session_response('legal_required');
                    }
                }
            } catch (PDOException $guardError) {
                if ($guardError->getCode() !== '42703') {
                    throw $guardError;
                }
            }
            if (function_exists('stridebr_timing_measure')) stridebr_timing_measure('session_guard', $guardStartedAt, 'Validação da sessão');
        }
    }

}
