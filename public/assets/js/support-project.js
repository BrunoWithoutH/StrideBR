(() => {
    const t = (key) => window.StrideBRI18n.t(key)
    const key = document.querySelector('[data-donation-pix]')
    const payload = document.querySelector('[data-donation-pix-payload]')
    const status = document.querySelector('#support-project-copy-status')

    for (const [selector, value] of [
        ['[data-copy-donation-pix]', key],
        ['[data-copy-donation-pix-payload]', payload],
    ]) {
        const button = document.querySelector(selector)
        if (!button || !value || !status) continue
        const label = button.textContent
        let resetLabel
        button.addEventListener('click', async () => {
            window.clearTimeout(resetLabel)
            status.textContent = ''
            try {
                await navigator.clipboard.writeText(value.textContent)
                button.textContent = status.textContent = t('common.copied')
            } catch {
                window.getSelection()?.selectAllChildren(value)
                button.textContent = label
                status.textContent = t('common.copy_selected_manually')
            }
            resetLabel = window.setTimeout(() => { button.textContent = label }, 1600)
        })
    }

    const canvas = document.querySelector('[data-donation-pix-qr]')
    if (!canvas || !payload || !window.StrideBRQR) return
    const { QRCode, ErrorCorrectLevel } = window.StrideBRQR
    const qr = new QRCode(-1, ErrorCorrectLevel.M)
    qr.addData(payload.textContent)
    qr.make()

    const modules = qr.getModuleCount()
    const margin = 4
    const scale = 6
    const context = canvas.getContext('2d')
    if (!context) return
    canvas.width = canvas.height = (modules + 2 * margin) * scale
    context.fillStyle = '#fff'
    context.fillRect(0, 0, canvas.width, canvas.height)
    context.fillStyle = '#000'
    for (let row = 0; row < modules; row += 1) {
        for (let column = 0; column < modules; column += 1) {
            if (qr.isDark(row, column)) {
                context.fillRect((column + margin) * scale, (row + margin) * scale, scale, scale)
            }
        }
    }
    canvas.hidden = false
})()
