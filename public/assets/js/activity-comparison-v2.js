(() => {
    const dataNode = document.getElementById('activity-comparison-v2-data')
    const chart = document.querySelector('[data-comparison-chart]')
    const picker = document.querySelector('[data-comparison-metrics]')
    if (!dataNode || !chart || !picker) return
    let payload
    try { payload = JSON.parse(dataNode.textContent) } catch { return }

    const t = (key, values = {}) => window.StrideBRI18n.t(key, values)
    const number = value => value !== null && value !== undefined && value !== '' && Number.isFinite(Number(value))
    const locale = document.documentElement.lang
    const decimal = (value, digits = 0) => value.toLocaleString(locale, {maximumFractionDigits: digits})
    const pace = value => {
        const seconds = Math.round(value)
        return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}/km`
    }
    const definitions = {
        pace: {label: 'compare.metric_pace', format: pace, invert: true},
        speed: {label: 'compare.metric_speed', format: value => `${decimal(value * 3.6, 1)} km/h`},
        heart_rate: {label: 'compare.metric_heart_rate', format: value => `${decimal(value)} bpm`},
        altitude: {label: 'compare.metric_altitude', format: value => `${decimal(value)} m`},
        cadence: {label: 'compare.metric_cadence', format: value => decimal(value)},
    }
    const samples = key => Array.isArray(payload[key]?.streams?.samples) ? payload[key].streams.samples : []
    const accepts = (side, metric) => metric !== 'pace' || payload[side]?.streams?.sport?.derived_metric === 'pace_km'
    const metrics = Object.keys(definitions).filter(key => ['a', 'b'].some(side => accepts(side, key) && samples(side).some(row => number(row.x) && number(row[key]))))
    const values = chart.closest('section')?.querySelector('[data-comparison-values]')
    let activeMetric = null
    const groupsFor = (rows, metric) => {
        const groups = []
        let group = []
        for (const row of rows) {
            const known = number(row.x) && number(row[metric])
            if ((!known || Number(row.gap_before_ms) > 0) && group.length) {
                groups.push(group)
                group = []
            }
            if (known) group.push({x:Number(row.x), y:Number(row[metric])})
        }
        if (group.length) groups.push(group)
        return groups
    }
    const render = metric => {
        const definition = definitions[metric]
        const seriesA = groupsFor(accepts('a', metric) ? samples('a') : [], metric)
        const seriesB = groupsFor(accepts('b', metric) ? samples('b') : [], metric)
        const points = [...seriesA.flat(), ...seriesB.flat()]
        const min = Math.min(...points.map(point => point.y))
        const max = Math.max(...points.map(point => point.y))
        const maxX = Math.max(1, ...points.map(point => point.x))
        const width = Math.max(240, chart.clientWidth)
        const right = width - 18
        const format = definition.format
        const draw = (series, side) => series.map(group => {
            const coordinates = group.map(point => {
                const x = 72 + (point.x / maxX) * (right - 72)
                const ratio = max === min ? .5 : (point.y - min) / (max - min)
                const y = 34 + (definition.invert ? ratio : 1 - ratio) * 144
                return [x.toFixed(1), y.toFixed(1)]
            })
            const [x, y] = coordinates[0]
            if (coordinates.length === 1) return `<circle class="series-${side}" cx="${x}" cy="${y}" r="3"/>`
            return `<polyline class="series-${side}" points="${coordinates.map(point => point.join(',')).join(' ')}"/>`
        }).join('')
        chart.innerHTML = `<svg viewBox="0 0 ${width} 208" preserveAspectRatio="none" aria-hidden="true"><path class="grid" d="M72 28 V184 H${right}" fill="none"/><text x="5" y="38">${format(definition.invert ? min : max)}</text><text x="5" y="178">${format(definition.invert ? max : min)}</text><text x="72" y="201">0 km</text><text x="${right}" y="201" text-anchor="end">${decimal(maxX / 1000, 2)} km</text>${draw(seriesA, 'a')}${draw(seriesB, 'b')}</svg>`
        if (values) {
            const range = series => {
                const observed = series.flat().map(point => point.y)
                if (!observed.length) return t('progress.metric_not_recorded')
                const lower = Math.min(...observed)
                const upper = Math.max(...observed)
                return lower === upper ? format(lower) : `${format(lower)} – ${format(upper)}`
            }
            values.textContent = `${t(definition.label)} · ${t('compare.activity_a')}: ${range(seriesA)} · ${t('compare.activity_b')}: ${range(seriesB)}`
        }
    }
    if (!metrics.length) {
        chart.hidden = true
        if (values) values.textContent = t('compare.no_curves')
        return
    }
    for (const metric of metrics) {
        const button = document.createElement('button')
        button.type = 'button'
        button.textContent = t(definitions[metric].label)
        button.setAttribute('aria-pressed', 'false')
        button.addEventListener('click', () => {
            activeMetric = metric
            for (const item of picker.querySelectorAll('button')) {
                item.classList.toggle('is-active', item === button)
                item.setAttribute('aria-pressed', String(item === button))
            }
            render(metric)
        })
        picker.append(button)
    }
    picker.firstElementChild.click()
    const observer = new ResizeObserver(() => {
        if (!chart.isConnected) observer.disconnect()
        else if (activeMetric && chart.clientWidth) render(activeMetric)
    })
    observer.observe(chart)
})()
