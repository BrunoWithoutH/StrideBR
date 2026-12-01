(() => {
    const form = document.getElementById('activity-form')
    if (!form) return
    let frame = 0
    let correctionUntil = 0
    const keepFocusAboveActions = () => {
        cancelAnimationFrame(frame)
        frame = requestAnimationFrame(() => {
            const viewport = window.visualViewport
            form.style.setProperty('--activity-visual-height', `${Math.round(viewport?.height || innerHeight)}px`)
            const field = document.activeElement
            if (!(field instanceof HTMLElement) || !form.contains(field) || !field.matches('input,textarea,select,[contenteditable="true"]')) return
            const actions = form.querySelector('.activity-form-actions')
            if (!actions) return
            const box = field.getBoundingClientRect()
            const footer = actions.getBoundingClientRect()
            const bottom = Math.min(footer.top, (viewport?.height || innerHeight) + (viewport?.offsetTop || 0)) - 12
            if (box.bottom > bottom) form.scrollBy({top: box.bottom - bottom, behavior: 'auto'})
        })
    }
    const focusOrResize = () => { correctionUntil = performance.now() + 250; keepFocusAboveActions() }
    form.addEventListener('focusin', focusOrResize)
    form.addEventListener('scroll', () => { if (performance.now() < correctionUntil) keepFocusAboveActions() }, {passive: true})
    window.addEventListener('resize', focusOrResize)
    window.visualViewport?.addEventListener('resize', focusOrResize)
})()
