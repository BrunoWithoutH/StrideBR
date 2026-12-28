(() => {
    const t = (key, values = {}, fallback = key) => window.StrideBRI18n?.t?.(key, values, fallback) ?? fallback
    const parseJson = selector => {
        const node = document.querySelector(selector);
        if (!node) return {};
        try { return JSON.parse(node.textContent || '{}'); } catch (_) { return {}; }
    };

    const page = document.querySelector('[data-library-page]');
    const tabLinks = [...document.querySelectorAll('[data-library-tab]')];
    const tabViews = [...document.querySelectorAll('[data-library-view]')];
    const headingActions = [...document.querySelectorAll('[data-library-heading-actions]')];
    const tabHelp = [...document.querySelectorAll('[data-library-tab-help]')];
    const exerciseUndo = document.querySelector('[data-library-exercise-undo]');
    const nameReviewDialog = document.querySelector('[data-name-review-dialog]');
    const nameReviewTrigger = document.querySelector('[data-open-name-review]');
    nameReviewTrigger?.addEventListener('click', () => nameReviewDialog?.showModal());
    nameReviewDialog?.querySelector('[data-close-name-review]')?.addEventListener('click', () => nameReviewDialog.close());
    nameReviewDialog?.addEventListener('close', () => nameReviewTrigger?.focus());
    nameReviewDialog?.querySelectorAll('[data-name-review-keep]').forEach(button => button.addEventListener('click', () => {
        button.closest('[data-name-review-item]')?.remove();
        if (!nameReviewDialog.querySelector('[data-name-review-item]')) nameReviewDialog.close();
        else nameReviewDialog.querySelector('[data-close-name-review]')?.focus();
    }));
    const setLibraryTab = (tab, {push = true} = {}) => {
        if (!page || !['treinos', 'exercicios'].includes(tab)) return;
        page.dataset.libraryActiveTab = tab;
        tabLinks.forEach(link => {
            const active = link.dataset.libraryTab === tab;
            link.classList.toggle('is-active', active);
            link.setAttribute('aria-current', active ? 'page' : 'false');
        });
        headingActions.forEach(group => { group.hidden = group.dataset.libraryHeadingActions !== tab; });
        tabHelp.forEach(help => { help.hidden = help.dataset.libraryTabHelp !== tab; });
        tabViews.forEach(view => {
            const active = view.dataset.libraryView === tab;
            view.hidden = !active;
            view.classList.toggle('is-active', active);
            if (active) {
                view.classList.remove('is-entering');
                requestAnimationFrame(() => view.classList.add('is-entering'));
            }
        });
        if (exerciseUndo) exerciseUndo.hidden = tab !== 'exercicios';
        if (push) {
            const url = new URL(window.location.href);
            url.pathname = '/user/biblioteca.php';
            url.searchParams.set('tab', tab);
            url.searchParams.delete('edit');
            history.pushState({libraryTab: tab}, '', `${url.pathname}${url.search}${url.hash}`);
        }
    };
    tabLinks.forEach(link => link.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        setLibraryTab(link.dataset.libraryTab || 'treinos');
    }));
    window.addEventListener('popstate', () => {
        const tab = new URL(window.location.href).searchParams.get('tab') || 'treinos';
        setLibraryTab(tab, {push: false});
    });

    const lockBody = locked => {
        document.documentElement.classList.toggle('has-library-modal', locked);
        document.body.classList.toggle('has-library-modal', locked);
    };

    const removeQuery = key => {
        const url = new URL(window.location.href);
        if (!url.searchParams.has(key)) return;
        url.searchParams.delete(key);
        history.replaceState({}, '', `${url.pathname}${url.search}${url.hash}`);
    };

    const workoutModal = document.querySelector('[data-workout-library-modal]');
    const workoutForm = workoutModal?.querySelector('[data-workout-library-form]');
    const workoutData = parseJson('[data-workout-library-data]');
    let workoutTrigger = null;

    const closeWorkoutModal = () => {
        if (!workoutModal) return;
        workoutModal.hidden = true;
        lockBody(false);
        removeQuery('edit');
        if (workoutTrigger?.isConnected) workoutTrigger.focus({preventScroll: true});
        workoutTrigger = null;
    };

    const openWorkoutModal = (id, trigger = null) => {
        if (!workoutModal || !workoutForm) return;
        workoutTrigger = trigger;
        const item = id ? workoutData[String(id)] : null;
        workoutForm.reset();
        const set = (name, value) => {
            const field = workoutForm.elements.namedItem(name);
            if (field) field.value = value == null ? '' : String(value);
        };
        set('idtreino_modelo', item?.idtreino_modelo || '');
        set('titulo', item?.titulo || '');
        set('codigo', item?.codigo || '');
        set('foco', item?.foco || '');
        set('idmodalidade', item?.idmodalidade || '');
        set('descricao', item?.descricao || '');

        const title = workoutModal.querySelector('[data-library-modal-title]');
        if (title) title.textContent = item ? t('library.edit_workout', {}, 'Edit workout') : t('library.new_workout', {}, 'New workout');
        const subtitle = workoutModal.querySelector('[data-library-modal-subtitle]');
        if (subtitle) subtitle.textContent = item ? t('library.edit_workout_help', {}, 'Change general details without changing schedule times.') : t('library.new_workout_help', {}, 'Create a reusable workout for schedules.');

        const propagate = workoutModal.querySelector('[data-workout-propagate]');
        const propagateCheck = workoutForm.elements.namedItem('propagar_vinculados');
        if (propagate) propagate.hidden = !item || Number(item.usos_total) < 1;
        const saveOnly = workoutForm.querySelector('[data-library-save-only]');
        const saveAndContinue = workoutForm.querySelector('[data-library-save-continue]');
        saveOnly?.classList.toggle('primary-button', Boolean(item));
        saveOnly?.classList.toggle('secondary-button', !item);
        if (saveAndContinue) {
            saveAndContinue.hidden = Boolean(item);
            saveAndContinue.disabled = Boolean(item);
        }
        if (propagateCheck) propagateCheck.checked = Boolean(item);
        const uses = workoutModal.querySelector('[data-workout-uses]');
        if (uses) uses.textContent = String(item?.usos_total || 0);

        const exercisesLink = workoutModal.querySelector('[data-workout-exercises-link]');
        if (exercisesLink) {
            if (item) {
                exercisesLink.hidden = false;
                const destination = new URL(window.location.href);
                destination.searchParams.set('tab', 'treinos');
                destination.searchParams.delete('edit');
                const returnTo = encodeURIComponent(destination.pathname + destination.search);
                exercisesLink.href = `/user/exerciciostreinomodelo.php?idtreino_modelo=${encodeURIComponent(item.idtreino_modelo)}&return_to=${returnTo}`;
            } else {
                exercisesLink.hidden = true;
                exercisesLink.removeAttribute('href');
            }
        }

        setLibraryTab('treinos', {push: false});
        workoutModal.hidden = false;
        lockBody(true);
        requestAnimationFrame(() => workoutForm.elements.namedItem('titulo')?.focus());
    };

    document.addEventListener('click', event => {
        const editWorkout = event.target.closest('[data-edit-workout-library]');
        if (editWorkout) {
            event.preventDefault();
            openWorkoutModal(editWorkout.dataset.editWorkoutLibrary || '', editWorkout);
            return;
        }
        const newWorkout = event.target.closest('[data-new-workout-library]');
        if (newWorkout) {
            event.preventDefault();
            openWorkoutModal('', newWorkout);
            return;
        }
        if (event.target.closest('[data-close-workout-library]')) {
            event.preventDefault();
            closeWorkoutModal();
        }
    });

    if (workoutForm) document.querySelectorAll('[data-new-workout-library]').forEach(button => { button.disabled = false; });
    if (workoutModal && !workoutModal.hidden) openWorkoutModal(workoutModal.dataset.initialEdit || '');

    const exerciseModal = document.querySelector('[data-exercise-library-modal]');
    const exerciseForm = exerciseModal?.querySelector('[data-exercise-library-form]');
    const exerciseData = parseJson('[data-exercise-library-data]');

    const closeExerciseModal = () => {
        if (!exerciseModal) return;
        exerciseModal.hidden = true;
        lockBody(false);
        removeQuery('edit');
    };

    const openExerciseModal = id => {
        if (!exerciseModal || !exerciseForm) return;
        const item = id ? exerciseData[String(id)] : null;
        exerciseForm.reset();
        const set = (name, value) => {
            const field = exerciseForm.elements.namedItem(name);
            if (field) field.value = value == null ? '' : String(value);
        };
        set('action', item ? 'update_exercise' : 'create_exercise');
        set('idexercicio', item?.idexercicio || '');
        set('nome', item?.nome || '');
        set('descricao', item?.descricao || '');
        set('imagem_url', item?.imagem_url || '');
        set('video_url', item?.video_url || '');
        set('aliases', item?.aliases || '');
        set('equipamento', item?.equipamento || '');
        set('tipo_registro', item?.tipo_registro || 'load_reps');

        exerciseForm.querySelectorAll('[data-category-option]').forEach(input => {
            input.checked = Boolean(item?.categorias?.includes(String(input.value)));
        });
        exerciseForm.querySelectorAll('[data-modality-option]').forEach(input => {
            input.checked = Boolean(item?.modalidades?.includes(String(input.value)));
        });

        const title = exerciseModal.querySelector('[data-library-modal-title]');
        if (title) title.textContent = item ? t('library.edit_exercise', {}, 'Edit exercise') : t('library.new_exercise', {}, 'New exercise');
        const submit = exerciseModal.querySelector('[data-exercise-submit]');
        if (submit) submit.textContent = item ? t('library.save_changes', {}, 'Save changes') : t('library.save_exercise', {}, 'Save exercise');
        setLibraryTab('exercicios', {push: false});
        exerciseModal.hidden = false;
        lockBody(true);
        requestAnimationFrame(() => exerciseForm.elements.namedItem('nome')?.focus());
    };

    const categoryModal = document.querySelector('[data-category-library-modal]');
    const closeCategoryModal = () => {
        if (!categoryModal) return;
        categoryModal.hidden = true;
        lockBody(false);
    };

    document.addEventListener('click', event => {
        const editExercise = event.target.closest('[data-edit-exercise]');
        if (editExercise) {
            event.preventDefault();
            openExerciseModal(editExercise.dataset.editExercise || '');
            return;
        }
        if (event.target.closest('[data-new-exercise]')) {
            event.preventDefault();
            openExerciseModal('');
            return;
        }
        if (event.target.closest('[data-close-exercise-library]')) {
            event.preventDefault();
            closeExerciseModal();
            return;
        }
        if (event.target.closest('[data-new-category]')) {
            event.preventDefault();
            if (categoryModal) {
                categoryModal.hidden = false;
                lockBody(true);
                requestAnimationFrame(() => categoryModal.querySelector('input[name="nome"]')?.focus());
            }
            return;
        }
        if (event.target.closest('[data-close-category-library]')) {
            event.preventDefault();
            closeCategoryModal();
        }
    });

    if (exerciseModal && !exerciseModal.hidden) openExerciseModal(exerciseModal.dataset.initialEdit || '');

    const detailDialog = document.querySelector('[data-exercise-detail-dialog]');
    const detailText = (selector, value) => {
        const node = detailDialog?.querySelector(selector);
        if (node) node.textContent = value || '—';
    };
    const closeDetailDialog = () => {
        if (detailDialog?.open) detailDialog.close();
    };
    document.addEventListener('click', event => {
        const trigger = event.target.closest('[data-exercise-detail]');
        if (trigger && detailDialog) {
            detailText('[data-exercise-detail-name]', trigger.dataset.name || '');
            const {primary, equipment, tracking} = trigger.dataset;
            detailText('[data-exercise-detail-primary]', primary ? t(`exercise.muscle.${primary}`, {}, primary) : '—');
            detailText('[data-exercise-detail-equipment]', equipment ? t(`exercise.equipment.${equipment}`, {}, equipment) : '—');
            detailText('[data-exercise-detail-tracking]', tracking ? t(`exercise.tracking.${tracking}`, {}, '—') : '—');
            detailText('[data-exercise-detail-aliases]', trigger.dataset.aliases || '—');
            detailText('[data-exercise-detail-origin]', trigger.dataset.origin === 'personal' ? t('library.personal_exercise', {}, 'Personal exercise') : t('library.stridebr_catalog', {}, 'StrideBR catalog'));
            const aliasRow = detailDialog.querySelector('[data-exercise-detail-alias-row]');
            if (aliasRow) aliasRow.hidden = !trigger.dataset.aliases;
            detailDialog.showModal();
            return;
        }
        if (event.target.closest('[data-close-exercise-detail]')) closeDetailDialog();
    });

    const workoutSearch = document.querySelector('[data-workout-library-search]');
    if (workoutSearch && !workoutSearch.disabled) {
        const workoutCards = [...document.querySelectorAll('[data-workout-library-card]')];
        const status = document.querySelector('[data-workout-result-count]');
        const empty = document.querySelector('[data-workout-no-results]');
        const normalize = value => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
        const refreshWorkouts = () => {
            const value = workoutSearch.value.trim();
            const terms = normalize(value).split(/\s+/);
            let count = 0;
            workoutCards.forEach(card => {
                const text = normalize(card.dataset.searchText || '');
                card.hidden = !terms.every(term => text.includes(term));
                if (!card.hidden) count++;
            });
            if (status) status.textContent = t(`library.workout_count.${count === 1 ? 'one' : 'other'}`, {count}, String(count));
            if (empty) empty.hidden = count !== 0;
            const url = new URL(window.location.href);
            if (value) url.searchParams.set('workout_q', value);
            else url.searchParams.delete('workout_q');
            if (url.href !== window.location.href) history.replaceState(history.state, '', url);
            const context = document.querySelector('[data-workout-query-field]');
            if (context) context.value = value;
            tabLinks.forEach(link => {
                const tabUrl = new URL(link.href);
                if (value) tabUrl.searchParams.set('workout_q', value);
                else tabUrl.searchParams.delete('workout_q');
                link.href = tabUrl;
            });
            const returnUrl = new URL(url);
            returnUrl.searchParams.set('tab', 'treinos');
            returnUrl.searchParams.delete('edit');
            page.querySelectorAll('a[href*="exerciciostreinomodelo.php"], [data-schedule-library-model]').forEach(link => {
                const linkUrl = new URL(link.href);
                linkUrl.searchParams.set(link.hasAttribute('data-schedule-library-model') ? 'library_return' : 'return_to', returnUrl.pathname + returnUrl.search);
                link.href = linkUrl;
            });
        };
        workoutSearch.addEventListener('input', refreshWorkouts);
        empty?.querySelector('button')?.addEventListener('click', () => {
            workoutSearch.value = '';
            refreshWorkouts();
            workoutSearch.focus();
        });
        window.addEventListener('popstate', () => {
            workoutSearch.value = new URL(window.location.href).searchParams.get('workout_q') || '';
            refreshWorkouts();
        });
        refreshWorkouts();
    }

    document.addEventListener('keydown', event => {
        if (event.key !== 'Escape') return;
        if (workoutModal && !workoutModal.hidden) closeWorkoutModal();
        else if (exerciseModal && !exerciseModal.hidden) closeExerciseModal();
        else if (categoryModal && !categoryModal.hidden) closeCategoryModal();
        else if (detailDialog?.open) closeDetailDialog();
    });
})();
