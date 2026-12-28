(() => {
    const helpButton = document.querySelector('[data-zones-page-help]')
    const helpDialog = document.querySelector('[data-zones-help-dialog]')
    helpButton?.addEventListener('click', () => {
        if (typeof helpDialog?.showModal === 'function') helpDialog.showModal()
        else helpDialog?.setAttribute('open', 'open')
    })
    helpDialog?.addEventListener('close', () => helpButton?.focus())

    const form = document.querySelector('[data-zone-form]')
    if (!form) return
    const rows = form.querySelector('[data-zone-rows]')
    const type = form.querySelector('[data-zone-type]')
    const unit = form.querySelector('[data-zone-unit]')
    const template = form.querySelector('[data-zone-row-template]')
    const add = form.querySelector('[data-zone-add]')
    const zoneRows = () => [...rows.querySelectorAll('[data-zone-row]')]
    const reindex = () => {
        zoneRows().forEach((row, index) => {
            row.querySelectorAll('input[name]').forEach(input => {
                input.name = input.name.replace(/zones\[\d+\]/, `zones[${index}]`)
            })
        })
        add.disabled = zoneRows().length >= 20
    }
    const syncType = () => {
        const pace = type.value === 'pace'
        unit.textContent = pace ? 'mm:ss/km' : 'bpm'
        rows.querySelectorAll('[data-zone-bound]').forEach(input => {
            input.placeholder = pace ? '5:30' : '160'
            input.inputMode = pace ? 'text' : 'numeric'
        })
    }
    rows.addEventListener('click', event => {
        const remove = event.target.closest('[data-zone-remove]')
        const row = remove?.closest('[data-zone-row]')
        if (!row || zoneRows().length <= 1) return
        const next = row.nextElementSibling || row.previousElementSibling
        row.remove()
        reindex()
        next?.querySelector('[data-zone-remove]')?.focus()
    })
    type.addEventListener('change', syncType)
    add.addEventListener('click', () => {
        if (zoneRows().length >= 20) return
        const row = template.content.firstElementChild.cloneNode(true)
        const code = row.querySelector('input[name$="[code]"]')
        const existing = new Set(zoneRows().map(item => item.querySelector('input[name$="[code]"]').value.trim().toUpperCase()))
        let nextNumber = zoneRows().length + 1
        while (existing.has(`Z${nextNumber}`)) nextNumber++
        code.value = code.placeholder = `Z${nextNumber}`
        rows.appendChild(row)
        reindex()
        syncType()
        code.focus()
    })
    reindex()
    syncType()
})()
