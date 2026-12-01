document.querySelectorAll('.showHidePw').forEach(button => {
    button.addEventListener('click', () => {
        const field = document.getElementById(button.getAttribute('aria-controls'))
        if (!field) return
        const show = field.type === 'password'
        field.type = show ? 'text' : 'password'
        button.textContent = show ? button.dataset.hideLabel : button.dataset.showLabel
        button.setAttribute('aria-pressed', String(show))
    })
})

document.querySelectorAll('[data-verification-code]').forEach(field => {
    field.addEventListener('input', () => {
        field.value = field.value.replace(/\D/g, '').slice(0, 6)
    })
})

;(() => {
    const remember = document.querySelector('input[name="remember"]')
    const google = document.querySelector('.auth-google-button')
    if (remember && google) remember.addEventListener('change', () => {
        const url = new URL(google.href)
        url.searchParams.set('remember', remember.checked ? '1' : '0')
        google.href = url.href
    })
})()
