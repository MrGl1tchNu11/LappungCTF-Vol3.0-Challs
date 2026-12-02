FROM php:8.5-cli

WORKDIR /var/www/html

COPY sites/index.php /var/www/html/index.php

# short_open_tag is Off on purpose: `<?=` must still work (it always does).
ENV PHP_INI_DIR=/usr/local/etc/php

EXPOSE 8000

CMD ["php", "-d", "short_open_tag=0", "-S", "0.0.0.0:8000", "-t", "/var/www/html"]
