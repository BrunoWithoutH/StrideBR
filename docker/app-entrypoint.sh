#!/bin/sh
set -eu
php /var/www/html/scripts/runtime_security_check.php
case "${STRIDEBR_APP_ENV:-development}" in
  development) ;;
  staging|production) php /var/www/html/scripts/config_check.php ;;
  *) echo 'Invalid APP_ENV' >&2; exit 1 ;;
esac
exec docker-php-entrypoint "$@"
