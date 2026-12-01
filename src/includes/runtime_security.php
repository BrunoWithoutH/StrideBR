<?php
declare(strict_types=1);

/** Reviewed PHP2Shell floors, 2026-11-10. Review on every PHP branch upgrade.
 * https://github.com/php/php-src/security/advisories/GHSA-w8hw-w9fx-j79w
 * Unknown branches fail closed until their compatibility/security review.
 */
function stridebr_runtime_security_errors(string $version, bool $uploadProgress): array
{
    $floors = ['8.4' => '8.4.27', '8.5' => '8.5.12'];
    $branch = implode('.', array_slice(explode('.', $version), 0, 2));
    $errors = [];
    if (!isset($floors[$branch]) || version_compare($version, $floors[$branch], '<')) {
        $errors[] = 'PHP runtime below reviewed security floor or unreviewed branch: ' . $version;
    }
    if ($uploadProgress) $errors[] = 'session.upload_progress.enabled must be Off';
    return $errors;
}
