<?php $localeMode = stridebr_locale_preference(); ?>
<form class="public-locale-picker" method="get">
    <?php foreach (['invite', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'] as $parameter): ?>
        <?php if (is_string($_GET[$parameter] ?? null)): ?><input type="hidden" name="<?php echo stridebr_e($parameter); ?>" value="<?php echo stridebr_e($_GET[$parameter]); ?>"><?php endif; ?>
    <?php endforeach; ?>
    <label><?php echo stridebr_e(stridebr_t('settings.language')); ?>
        <select name="lang">
            <option value="auto"<?php echo $localeMode === 'auto' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('settings.language_auto')); ?></option>
            <?php foreach (stridebr_locale_registry() as $code => $language): ?>
                <option value="<?php echo stridebr_e($code); ?>"<?php echo $localeMode === $code ? ' selected' : ''; ?>><?php echo stridebr_e($language['autonym']); ?></option>
            <?php endforeach; ?>
        </select>
    </label>
    <button type="submit" class="secondary-button"><?php echo stridebr_e(stridebr_t('common.apply')); ?></button>
</form>
