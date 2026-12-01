/* Floating details menu: top layer, with a body portal for older browsers.
 * Keep the original nodes/listeners; never copy action state or lock scrolling. */
(() => {
    'use strict'
    let active = null
    const items = () => active ? [...active.panel.querySelectorAll('summary, a[href], button:not(:disabled)')].filter(el => el.getClientRects().length && !el.closest('[hidden]')) : []
    const close = (focus = false) => {
        if (!active) return
        const {root, trigger, panel, marker, shell, observer, lifecycle, originalStyle} = active
        active = null
        observer.disconnect()
        lifecycle.disconnect()
        if (typeof panel.hidePopover === 'function' && panel.matches(':popover-open')) panel.hidePopover()
        panel.removeAttribute('popover')
        panel.removeAttribute('data-floating-action-panel')
        if (originalStyle === null) panel.removeAttribute('style')
        else panel.setAttribute('style', originalStyle)
        if (marker) { marker.replaceWith(panel); shell.remove() }
        root.open = false
        root.querySelectorAll('details[open]').forEach(el => { el.open = false })
        trigger.setAttribute('aria-expanded', 'false')
        if (focus && trigger.isConnected) trigger.focus({preventScroll: true})
    }
    const position = () => {
        if (!active) return
        const {root, trigger, panel} = active
        if (!root.isConnected || !trigger.getClientRects().length || !root.open) { close(); return }
        const viewport = window.visualViewport
        const left = viewport?.offsetLeft || 0, top = viewport?.offsetTop || 0
        const width = viewport?.width || innerWidth, height = viewport?.height || innerHeight
        const set = (key, value) => panel.style.setProperty(key, value, 'important')
        set('position', 'fixed'); set('margin', '0'); set('bottom', 'auto'); set('right', 'auto')
        set('min-width', '0'); set('width', `${Math.min(260, width - 24)}px`)
        set('max-width', `${width - 24}px`); set('max-height', `${height - 24}px`)
        set('overflow', 'auto'); set('display', 'flex'); set('flex-direction', 'column')
        const anchor = trigger.getBoundingClientRect(), box = panel.getBoundingClientRect()
        const below = anchor.bottom + 6
        const y = below + box.height <= top + height - 12 ? below : anchor.top - box.height - 6
        set('left', `${Math.max(left + 12, Math.min(anchor.right - box.width, left + width - box.width - 12))}px`)
        set('top', `${Math.max(top + 12, Math.min(y, top + height - box.height - 12))}px`)
    }
    const open = root => {
        close()
        const trigger = root.querySelector(':scope > summary'), panel = root.querySelector(':scope > div')
        if (!trigger || !panel) return
        root.open = true
        trigger.setAttribute('aria-expanded', 'true')
        trigger.setAttribute('aria-haspopup', 'menu')
        let marker = null, shell = null
        const originalStyle = panel.getAttribute('style')
        panel.setAttribute('data-floating-action-panel', '')
        if (typeof panel.showPopover === 'function') {
            panel.setAttribute('popover', 'manual')
            panel.showPopover()
        } else {
            marker = document.createComment('action menu position')
            panel.before(marker)
            shell = document.createElement('div')
            shell.className = root.className
            shell.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:var(--z-popover,50)'
            panel.style.pointerEvents = 'auto'
            shell.append(panel); document.body.append(shell)
        }
        const observer = new ResizeObserver(position)
        const lifecycle = new MutationObserver(position)
        active = {root, trigger, panel, marker, shell, observer, lifecycle, originalStyle}
        for (let parent = root; parent; parent = parent.parentElement) {
            lifecycle.observe(parent, {attributes: true, attributeFilter: ['hidden', 'class', 'open'], childList: true})
        }
        observer.observe(panel)
        position()
    }
    document.addEventListener('click', event => {
        const trigger = event.target.closest('[data-detail-actions-menu] > summary')
        if (trigger) {
            event.preventDefault()
            active?.trigger === trigger ? close(true) : open(trigger.parentElement)
        } else if (active && !active.panel.contains(event.target)) close(true)
        else if (active && event.target.closest('a[href], button')) close(true)
    })
    document.addEventListener('keydown', event => {
        if (!active) return
        if (event.key === 'Escape') { event.preventDefault(); event.stopImmediatePropagation(); close(true); return }
        const list = items(), index = list.indexOf(document.activeElement)
        if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
            event.preventDefault()
            const next = event.key === 'Home' ? 0 : event.key === 'End' ? list.length - 1 : (index + (event.key === 'ArrowUp' ? -1 : 1) + list.length) % list.length
            list[next]?.focus()
        }
    }, true)
    document.addEventListener('focusin', event => {
        if (active && event.target !== active.trigger && !active.panel.contains(event.target)) close()
    })
    document.addEventListener('toggle', event => {
        if (active && event.target === active.root && !active.root.open) close()
    }, true)
    window.addEventListener('resize', position)
    document.addEventListener('scroll', position, true)
    window.visualViewport?.addEventListener('resize', position)
    window.visualViewport?.addEventListener('scroll', position)
})()
