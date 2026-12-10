<div data-exchange-export-results>
    <?php if ($registros === []): ?>
        <div class="exchange-empty"><strong><?php echo stridebr_e(stridebr_t('exchange.no_export_activity')); ?></strong><p><?php echo stridebr_e(stridebr_t('exchange.no_export_activity_help')); ?></p><div class="exchange-empty-actions"><a class="primary-button" href="/user/atividades.php?new=1"><?php echo stridebr_e(stridebr_t('progress.log_activity')); ?></a><a class="secondary-button" href="#importar"><?php echo stridebr_e(stridebr_t('schedule.import_file')); ?></a></div></div>
    <?php else: ?>
        <div class="exchange-export-list">
            <?php foreach ($registros as $registro):
                $id = (string) $registro['idregistro'];
                $hasRoute = stridebr_db_bool($registro['rota_disponivel'] ?? false) || stridebr_db_bool($registro['rota_importada_disponivel'] ?? false);
                $date = new DateTimeImmutable((string) $registro['data_inicio']);
            ?>
            <article class="exchange-export-row">
                <div class="exchange-export-main">
                    <strong data-user-content><?php echo stridebr_e((string) ($registro['titulo'] ?: stridebr_sport_name((string) ($registro['modalidade_slug'] ?? ''), (string) $registro['modalidade_nome']))); ?></strong>
                    <span><?php echo stridebr_e(stridebr_sport_name((string) ($registro['modalidade_slug'] ?? ''), (string) $registro['modalidade_nome'])); ?> · <?php echo stridebr_e(stridebr_format_datetime_short($date)); ?></span>
                </div>
                <div class="exchange-export-actions">
                    <?php if ($hasRoute): ?><a href="/user/exportar-atividade.php?id=<?php echo rawurlencode($id); ?>&format=gpx"><?php echo stridebr_e(stridebr_t('exchange.export_format', ['format' => 'GPX'])); ?></a><?php endif; ?>
                    <a href="/user/exportar-atividade.php?id=<?php echo rawurlencode($id); ?>&format=tcx"><?php echo stridebr_e(stridebr_t('exchange.export_format', ['format' => 'TCX'])); ?></a>
                    <a href="/user/exportar-atividade.php?id=<?php echo rawurlencode($id); ?>&format=json"><?php echo stridebr_e(stridebr_t('exchange.export_format', ['format' => 'JSON'])); ?></a>
                    <?php if (stridebr_db_bool($registro['original_disponivel'] ?? false)): ?>
                        <a class="is-source" href="/user/exportar-atividade.php?id=<?php echo rawurlencode($id); ?>&format=original"><?php echo stridebr_e(stridebr_t('exchange.original')); ?> <?php echo strtoupper(stridebr_e((string) ($registro['formato'] ?? ''))); ?></a>
                    <?php endif; ?>
                </div>
            </article>
            <?php endforeach; ?>
        </div>
    <?php endif; ?>
</div>
