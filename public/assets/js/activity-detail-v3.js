(() => {
    const states = new WeakMap()
    const t = (key, fallback, values = {}) => window.StrideBRI18n?.t?.(key, values, fallback) ?? fallback
    const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[char]))
    const number = (value, digits = 1) => Number.isFinite(Number(value)) ? (window.StrideBRI18n?.number?.(Number(value), digits) ?? Number(value).toLocaleString(undefined, {maximumFractionDigits: digits})) : '—'
    const duration = value => {
        const seconds = Number(value)
        if (!Number.isFinite(seconds) || seconds < 0) return '—'
        const total = Math.round(seconds)
        const hours = Math.floor(total / 3600)
        const minutes = Math.floor((total % 3600) / 60)
        const secs = total % 60
        return hours > 0 ? `${hours}:${String(minutes).padStart(2,'0')}:${String(secs).padStart(2,'0')}` : `${minutes}:${String(secs).padStart(2,'0')}`
    }
    const elapsed = ms => duration(Number(ms) / 1000)
    const distance = value => {
        const meters = Number(value)
        if (!Number.isFinite(meters)) return '—'
        return meters >= 1000 ? `${number(meters / 1000, meters >= 10000 ? 1 : 2)} km` : `${number(meters, 0)} m`
    }
    const pace = value => {
        const seconds = Number(value)
        if (!Number.isFinite(seconds) || seconds <= 0) return '—'
        const whole = Math.round(seconds)
        return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2,'0')}/km`
    }
    const pace100 = value => {
        const seconds = Number(value)
        if (!Number.isFinite(seconds) || seconds <= 0) return '—'
        const whole = Math.round(seconds)
        return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2,'0')}/100m`
    }
    const speed = value => Number.isFinite(Number(value)) ? `${number(value, 1)} km/h` : '—'
    const percent = value => Number.isFinite(Number(value)) ? `${number(value, 1)}%` : '—'
    const fetchJson = async (url, {signal = undefined, timeout = 12000} = {}) => {
        const controller = new AbortController()
        let timedOut = false
        const forwardAbort = () => controller.abort()
        signal?.addEventListener?.('abort', forwardAbort, {once:true})
        const timer = window.setTimeout(() => {
            timedOut = true
            controller.abort()
        }, timeout)
        try {
            const response = await fetch(url, {headers:{Accept:'application/json'}, credentials:'same-origin', signal:controller.signal})
            const payload = await response.json().catch(() => null)
            if (!response.ok || !payload?.ok) throw new Error(payload?.error || 'Não foi possível carregar os dados.')
            return payload.data
        } catch (error) {
            if (timedOut) throw new Error('A solicitação demorou demais. Tente novamente.')
            throw error
        } finally {
            window.clearTimeout(timer)
            signal?.removeEventListener?.('abort', forwardAbort)
        }
    }
    const requestData = async (state, key, url, timeout = 12000) => {
        state.controllers.get(key)?.abort()
        const controller = new AbortController()
        state.controllers.set(key, controller)
        try {
            const data = await fetchJson(url, {signal:controller.signal, timeout})
            if (state.destroyed) throw new DOMException('Aborted', 'AbortError')
            return data
        } finally {
            if (state.controllers.get(key) === controller) state.controllers.delete(key)
        }
    }
    const sourceLabel = activity => {
        const source = String(activity.origin_provider || activity.origin_kind || activity.origem || '').toLowerCase()
        const local = (pt, en) => document.documentElement.lang.startsWith('en') ? en : pt
        if (source === 'stridebr_android') return activity.origem === 'gps'
            ? t('activity.gps.source_app', local('GPS do app', 'App GPS'))
            : t('activity.source_app', local('Aplicativo', 'App'))
        if (activity.gps_web?.client_source === 'app') return t('activity.gps.source_app', local('GPS do app', 'App GPS'))
        if (activity.gps_web?.client_source === 'web' || source === 'gps_web') return t('activity.gps.source_web', 'GPS Web')
        const imported = t('activity.source_import', local('Importação', 'Import'))
        return ({
            gps: 'GPS', manual: t('activity.source_manual', local('Registro manual', 'Manual entry')), web: 'Web',
            strava: 'Strava', import: imported, importacao: imported,
            planned_workout_session: t('activity.source_workout', local('Sessão de treino planejado', 'Planned workout session')),
            workout_session: t('activity.source_workout_session', local('Sessão de treino', 'Workout session')),
            quick_register: t('activity.source_quick', local('Registro rápido', 'Quick log')),
        }[source] || (activity.origem === 'importacao' ? imported : ''))
    }
    const formatPerformance = (value, unit) => {
        if (value === null || value === undefined || !Number.isFinite(Number(value))) return '—'
        if (unit === 's_per_km') return pace(value)
        if (unit === 's_per_100m') return pace100(value)
        if (unit === 'km_h') return speed(value)
        return number(value, 2)
    }
    const visibleMetrics = items => (Array.isArray(items) ? items : []).filter(Boolean)
    const metricCards = items => {
        const clean = visibleMetrics(items).filter(item => String(item.rotulo || '').trim() && String(item.valor || '').trim())
        if (!clean.length) return ''
        return `<div class="activity-v3-metric-grid">${clean.map(item => `<div><span>${escapeHtml(item.rotulo)}</span><strong>${escapeHtml(item.valor)}</strong></div>`).join('')}</div>`
    }
    const infoRows = activity => {
        const rows = []
        const origin = sourceLabel(activity)
        if (origin) rows.push([t('activity.filter.source', 'Source'), origin])
        if (activity.competicao) rows.push([t('activity.filter.competition', 'Competition'), activity.competicao])
        if (activity.treino?.titulo) rows.push([t('activity.filter.workout', 'Workout'), activity.treino.titulo])
        if (activity.treino?.planned_date) {
            rows.push([t('home.planned', 'Planned'), activity.treino.planned_date])
            if (activity.data) rows.push([t('activity.performed_at', 'Recorded on'), [activity.data, activity.hora].filter(Boolean).join(' · ')])
        }
        if (Array.isArray(activity.equipamentos) && activity.equipamentos.length) rows.push([t('activity.equipment', 'Equipment'), activity.equipamentos.map(item => item.nome).filter(Boolean).join(' · ')])
        if (activity.esforco !== null && activity.esforco !== undefined) rows.push([t('activity.perceived_effort', 'Perceived effort'), `${activity.esforco}/10`])
        return rows
    }
    const routeCollections = activity => {
        const collect = sources => {
            const routes = []
            const seen = new Set()
            sources.forEach(route => {
                const coordinates = route?.geojson?.coordinates
                if (!Array.isArray(coordinates) || coordinates.length < 2) return
                const key = JSON.stringify(coordinates)
                if (seen.has(key)) return
                seen.add(key)
                routes.push({coordinates, breakIndices: Array.isArray(route?.break_indices) ? route.break_indices : []})
            })
            return routes
        }
        const unitRoutes = collect((Array.isArray(activity?.unidades) ? activity.unidades : []).map(unit => unit?.rota))
        return unitRoutes.length ? unitRoutes : collect([activity?.rota])
    }
    const routeProfileHtml = route => {
        const profile=Array.isArray(route?.perfil)?route.perfil:[]
        const points=profile.filter(point=>point?.distancia_m != null && point?.elevacao_m != null)
            .map(point=>({distance:Number(point.distancia_m),elevation:Number(point.elevacao_m)}))
            .filter(point=>Number.isFinite(point.distance)&&Number.isFinite(point.elevation))
        if(points.length<2)return ''
        const width=800,height=132,left=10,right=790,top=10,bottom=108
        const maxDistance=Math.max(...points.map(point=>point.distance),1)
        const min=Math.min(...points.map(point=>point.elevation)),max=Math.max(...points.map(point=>point.elevation)),range=Math.max(max-min,1)
        const line=points.map(point=>`${(left+Math.max(0,Math.min(1,point.distance/maxDistance))*(right-left)).toFixed(2)},${(bottom-(point.elevation-min)/range*(bottom-top)).toFixed(2)}`).join(' ')
        return `<div class="activity-v3-elevation-profile" data-elevation-profile><div><span>Perfil de elevação</span><small>${escapeHtml(`${number(min,0)}–${number(max,0)} m`)}</small></div><svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="Perfil de elevação entre ${number(min,0)} e ${number(max,0)} metros"><polygon points="${left},${bottom} ${line} ${right},${bottom}"></polygon><polyline points="${line}"></polyline></svg></div>`
    }
    const routeHtml = (activity, {saveAction = false, contextRail = false} = {}) => {
        const routes = routeCollections(activity)
        if (!routes.length) return ''
        const distanceValue = Number(activity?.rota?.distancia_m)
        const action = saveAction ? `<button type="button" class="activity-secondary-button activity-v3-route-save" data-save-activity-route="${escapeHtml(activity.id)}">Salvar rota</button>` : ''
        const route=activity?.rota||{}
        const elevation = [
            Number.isFinite(route.ganho_m) ? t('activity.route_gain_value', 'Ganho +{value} m', {value: number(route.ganho_m,0)}) : '',
            Number.isFinite(route.perda_m) ? t('activity.route_loss_value', 'Perda −{value} m', {value: number(route.perda_m,0)}) : '',
        ].filter(Boolean).join(' · ')
        const source = String(route.fonte_elevacao || '').toUpperCase()
        const elevationSource = source === 'OPEN-METEO-COPERNICUS'
            ? t('activity.elevation_source_terrain', 'Estimativa do terreno (Open-Meteo/Copernicus)')
            : ['TCX', 'GPX', 'FIT'].includes(source)
                ? t('activity.elevation_source_file', 'Altitudes do arquivo {format}', {format: source})
                : /^GPS_(APP|WEB)_DISPOSITIVO$/.test(source)
                    ? t('activity.elevation_source_device', 'Altitudes do dispositivo')
                    : t('activity.elevation_source_route', 'Elevação do percurso')
        const profile = routeProfileHtml(route)
        const elevationText = elevation ? `${elevation} · ${elevationSource}`
            : (profile ? elevationSource : t('activity.route_no_altitude', 'Sem dados de altitude no percurso'))
        return `<section class="activity-v3-route activity-map-frame${contextRail ? ' has-context-rail' : ''}" data-activity-v3-route><div class="activity-v3-section-head"><div><span>Percurso</span>${Number.isFinite(distanceValue) && distanceValue > 0 ? `<strong>${escapeHtml(distance(distanceValue))}</strong>` : ''}<small>${escapeHtml(elevationText)}</small></div>${action}</div><div class="activity-v3-map" data-activity-v3-map aria-label="Mapa da rota"></div><small class="activity-v3-map-fallback" data-activity-v3-map-status>Carregando mapa…</small>${profile}</section>`
    }
    const strengthHtml = activity => {
        const strength = activity?.forca
        if (!strength) return ''
        const exercises = Array.isArray(strength.exercicios) ? strength.exercicios : []
        return `<section class="activity-v3-section"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.strength_heading', 'Força'))}</span><strong>${escapeHtml(`${strength.total_exercicios || 0} exercícios · ${strength.total_series || 0} séries`)}</strong></div>${Number(strength.volume_kg) > 0 ? `<small>${escapeHtml(number(strength.volume_kg,0))} kg de volume</small>` : ''}</div><div class="activity-v3-strength-list">${exercises.map(exercise => `<article><header><strong>${escapeHtml(exercise.nome || 'Exercício')}</strong>${exercise.melhor_carga_kg !== null && exercise.melhor_carga_kg !== undefined ? `<small>Melhor carga: ${escapeHtml(number(exercise.melhor_carga_kg,2))} kg</small>` : ''}</header><div class="activity-v3-strength-sets">${(exercise.series || []).map(set => `<span class="${set.concluida ? '' : 'is-incomplete'}"><b>${escapeHtml(set.numero)}</b><strong>${set.carga_kg !== null ? `${escapeHtml(number(set.carga_kg,2))} kg` : '—'}</strong><em>${set.repeticoes !== null ? `${escapeHtml(set.repeticoes)} reps` : '—'}</em></span>`).join('')}</div></article>`).join('')}</div></section>`
    }
    const detailsHtml = activity => {
        const rows = infoRows(activity)
        const normalizedLabel = item => String(item?.rotulo || '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase()
        const seenLabels = new Set(visibleMetrics(activity.metricas).map(normalizedLabel))
        const units = (Array.isArray(activity.unidades) ? activity.unidades : []).map(unit => ({...unit, valores: visibleMetrics(unit.valores)})).filter(unit => unit.valores.length)
        const recordedValues = visibleMetrics(activity.dados)
        if (!activity.usa_trechos) recordedValues.push(...units.flatMap(unit => unit.valores))
        const data = recordedValues.filter(item => {
            const label = normalizedLabel(item)
            if (!label || !item.valor || seenLabels.has(label)) return false
            seenLabels.add(label)
            return true
        })
        const contextClass = rows.length >= 2 ? ' activity-v3-context is-rail-worthy' : ' activity-v3-context is-compact'
        const planningUrl = activity.treino?.planning_url
        const planningLink = planningUrl?.startsWith('/user/cronogramatreinos.php?')
            ? `<a class="activity-secondary-button" href="${escapeHtml(planningUrl)}">${escapeHtml(t('schedule.view_planning', 'View in schedule'))}</a>` : ''
        const context = rows.length ? `<section class="activity-v3-section${contextClass}"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.context', 'Contexto'))}</span></div>${planningLink}</div><div class="activity-v3-info-list">${rows.map(([label,value]) => `<div><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`).join('')}</div></section>` : ''
        const extraData = data.length ? `<section class="activity-v3-section"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.data_section', 'Dados'))}</span></div></div>${metricCards(data)}</section>` : ''
        const segments = activity.usa_trechos && units.length ? `<section class="activity-v3-section activity-v3-segments"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.segments_recorded', 'Trechos registrados'))}</span></div></div><div class="activity-v3-unit-list">${units.map(unit => `<article><div class="activity-v3-unit-title"><strong>${escapeHtml(unit.rotulo || t('activity.segment','Trecho'))}</strong>${unit.modalidade ? `<small> · ${escapeHtml(unit.modalidade)}</small>` : ''}</div><div class="activity-v3-unit-metrics">${visibleMetrics(unit.valores).filter(item=>String(item?.rotulo||'').trim()&&String(item?.valor||'').trim()).map(item=>`<span><b>${escapeHtml(item.valor)}</b><small>${escapeHtml(item.rotulo)}</small></span>`).join('')}</div></article>`).join('')}</div></section>` : ''
        const notes = activity.observacoes ? `<section class="activity-v3-section activity-v3-notes-section"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.notes', 'Observações'))}</span></div></div><p class="activity-v3-notes">${escapeHtml(activity.observacoes).replace(/\n/g,'<br>')}</p></section>` : ''
        const participantData=activity?.participants
        const entries=Array.isArray(participantData?.participants)?participantData.participants:[]
        const pending=participantData?.viewer_status==='pending'
        const participantRows=entries.filter(item=>item.status==='accepted'||(participantData?.can_manage&&item.status==='pending')).map(item=>`<div><span>${escapeHtml(item.name)}</span><strong>${escapeHtml(item.status==='pending'?t('activity.participants.pending','Convite pendente'):t('activity.participants.accepted','Participou'))}${participantData?.can_manage?` <button type="button" class="activity-v3-participant-remove" data-shared-remove="${escapeHtml(item.user_id)}">${escapeHtml(t('activity.participants.remove', 'Remover'))}</button>`:''}</strong></div>`).join('')
        const participants=participantData ? `<section class="activity-v3-section activity-v3-participants"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.participants.title', 'Participantes'))}</span></div>${participantData.can_manage?`<button type="button" class="activity-secondary-button" data-shared-add>${escapeHtml(t('activity.participants.add', 'Adicionar participante'))}</button>`:''}</div><div class="activity-v3-info-list"><div><span>${escapeHtml(participantData.owner?.name||'—')}</span><strong>${escapeHtml(t('activity.participants.owner', 'Registrou'))}</strong></div>${participantRows}</div>${pending?`<div class="activity-v3-participant-invite"><strong>${escapeHtml(t('activity.participants.invited_by', '{name} adicionou você a esta atividade.', {name:participantData.owner?.name || t('activity.participants.someone','Alguém')}))}</strong><span><button type="button" class="activity-primary-action" data-shared-respond="accept">${escapeHtml(t('activity.participants.accept', 'Aceitar'))}</button><button type="button" class="activity-secondary-button" data-shared-respond="decline">${escapeHtml(t('activity.participants.decline', 'Recusar'))}</button></span></div>`:''}${participantData?.viewer_status==='accepted'&&!participantData?.can_manage?`<button type="button" class="activity-secondary-button" data-shared-leave>${escapeHtml(t('activity.participants.leave', 'Sair da participação'))}</button>`:''}</section>`:''
        return `${context}${extraData}${segments}${participants}${notes}`
    }
    const tabsFor = activity => {
        const caps = activity?.stream_capabilities || {}
        const available = new Set(caps.available_streams || [])
        const graphable = ['pace','speed','heart_rate','altitude','elevation','cadence','power','temperature'].some(stream => available.has(stream))
        const tabs = [{id:'summary',label:t('activity.summary', 'Resumo')}]
        if (caps.has_streams && graphable) tabs.push({id:'charts',label:t('activity.detail_charts', 'Gráficos')})
        if (caps.has_streams && available.has('distance')) tabs.push({id:'splits',label:t('activity.detail_splits', 'Trechos por distância')})
        if (caps.has_laps) tabs.push({id:'laps',label:t('activity.detail_laps', 'Voltas')})
        if (caps.has_streams && (caps.has_heart_rate || available.has('pace'))) tabs.push({id:'zones',label:t('activity.detail_zones', 'Zonas')})
        if (caps.has_streams && graphable) tabs.push({id:'analysis',label:t('activity.filter.analysis', 'Análise')})
        return tabs
    }
    const shellHtml = (activity, mode = 'preview') => {
        if (mode === 'preview') {
            return `<div class="activity-v3 is-preview" data-activity-v3>${routeHtml(activity)}</div>`
        }
        const tabs = tabsFor(activity)
        const contextRail = infoRows(activity).length >= 2
        const summary = `${routeHtml(activity,{saveAction:true,contextRail})}${detailsHtml(activity)}${strengthHtml(activity)}`
        const tabBar = tabs.length > 1 ? `<nav class="activity-v3-tabs" role="tablist" aria-label="${escapeHtml(t('activity.detail_title', 'Detalhes da atividade'))}">${tabs.map((tab,index) => `<button type="button" id="activity-v3-tab-${tab.id}" role="tab" data-activity-v3-tab="${tab.id}" aria-controls="activity-v3-panel-${tab.id}" aria-selected="${index===0?'true':'false'}" tabindex="${index===0?'0':'-1'}">${escapeHtml(tab.label)}</button>`).join('')}</nav>` : ''
        const panels = tabs.map((tab,index) => `<section id="activity-v3-panel-${tab.id}"${tabs.length > 1 ? ` role="tabpanel" aria-labelledby="activity-v3-tab-${tab.id}"` : ''} class="activity-v3-panel" data-activity-v3-panel="${tab.id}"${index===0?'':' hidden'}>${tab.id==='summary' ? summary : ''}</section>`).join('')
        return `<div class="activity-v3 is-detail${tabs.length === 1 ? ' has-single-tab' : ''}" data-activity-v3>${tabBar}<div class="activity-v3-panels">${panels}</div></div>`
    }
    const bindRouteSave = (container, activity) => {
        const button=container.querySelector('[data-save-activity-route]')
        if(!button)return
        button.addEventListener('click',async()=>{
            const page=document.querySelector('[data-activities-page]')
            const token=page?.dataset.csrfToken||''
            const original=button.textContent
            button.disabled=true
            button.textContent='Salvando…'
            try{
                const body=new URLSearchParams({id:String(activity.id||''),csrf_token:token})
                const response=await fetch('/api/rota-salvar.php',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded;charset=UTF-8','Accept':'application/json'},credentials:'same-origin',body})
                const payload=await response.json().catch(()=>null)
                if(!response.ok||!payload?.ok)throw new Error(payload?.error||'Não foi possível salvar a rota.')
                const link=document.createElement('a')
                link.className='activity-secondary-button'
                link.href=`/user/rotas.php?id=${encodeURIComponent(payload.data.id)}`
                link.textContent='Abrir rota'
                button.replaceWith(link)
                window.StrideBRUI?.notify?.('Rota salva.','success')
            }catch(error){
                button.disabled=false
                button.textContent=original
                window.StrideBRUI?.notify?.(error?.message||'Não foi possível salvar a rota.','error')
            }
        })
    }
    const bindStatsToggle = (container, activity) => {
        const button=container.querySelector('[data-stats-activity]')
        if(!button)return
        button.addEventListener('click',async()=>{
            const page=document.querySelector('[data-activities-page]')
            const excluded=button.getAttribute('aria-pressed')!=='true'
            button.disabled=true
            try{
                const body=new URLSearchParams({id:activity.id,excluded:excluded?'1':'0',csrf_token:page?.dataset.csrfToken||''})
                const response=await fetch('/api/atividade-estatisticas.php',{method:'POST',headers:{Accept:'application/json','Content-Type':'application/x-www-form-urlencoded;charset=UTF-8'},body,credentials:'same-origin'})
                const payload=await response.json().catch(()=>null)
                if(!response.ok||!payload?.ok)throw new Error(payload?.error||'Não foi possível atualizar as estatísticas.')
                activity.excluded_from_stats=excluded
                button.setAttribute('aria-pressed',excluded?'true':'false')
                button.textContent=excluded ? t('activity.stats_include','Incluir nas estatísticas') : t('activity.stats_exclude','Excluir das estatísticas')
            }catch(error){window.alert(error.message||'Não foi possível atualizar as estatísticas.')}finally{button.disabled=false}
        })
    }
    const metricDefinitions = data => {
        const available = new Set(data.available_streams || [])
        const definitions = []
        const derived = String(data?.sport?.derived_metric || '')
        if (derived === 'pace_km' && available.has('pace')) definitions.push({id:'pace',label:t('activity.pace', 'Ritmo'),unit:'s_per_km',invert:true})
        else if (derived === 'pace_100m' && available.has('pace')) definitions.push({id:'pace',label:t('activity.pace', 'Ritmo'),unit:'s_per_100m',invert:true})
        else if (available.has('speed')) definitions.push({id:'speed',label:t('activity.speed', 'Velocidade'),unit:'m_s'})
        if (available.has('heart_rate')) definitions.push({id:'heart_rate',label:t('activity.filter.heart_rate', 'Frequência cardíaca'),unit:'bpm'})
        if (available.has('cadence')) definitions.push({id:'cadence',label:t('activity.detail_cadence', 'Cadência'),unit:data?.units?.cadence || 'spm'})
        if (available.has('power')) definitions.push({id:'power',label:t('activity.power', 'Potência'),unit:'W'})
        if (available.has('altitude') || available.has('elevation')) definitions.push({id:'altitude',label:t('activity.elevation', 'Elevação'),unit:'m'})
        if (available.has('temperature')) definitions.push({id:'temperature',label:t('activity.detail_temperature', 'Temperatura'),unit:'celsius'})
        return definitions
    }
    const metricValue = (sample, metric) => {
        const id = typeof metric === 'string' ? metric : metric?.id
        if (id === 'pace') return sample.pace
        if (id === 'speed') return Number.isFinite(Number(sample.speed)) ? Number(sample.speed) * 3.6 : null
        if (id === 'altitude') return sample.altitude ?? sample.elevation
        return id ? sample[id] : null
    }
    const metricFormat = (value, definition) => {
        if (!Number.isFinite(Number(value))) return '—'
        if (definition.id === 'pace') return definition.unit === 's_per_100m' ? pace100(value) : pace(value)
        if (definition.id === 'speed') return speed(value)
        if (definition.id === 'heart_rate') return `${number(value,0)} bpm`
        if (definition.id === 'cadence') return `${number(value,0)} ${definition.unit}`
        if (definition.id === 'power') return `${number(value,0)} W`
        if (definition.id === 'altitude') return `${number(value,0)} m`
        if (definition.id === 'temperature') return `${number(value,1)} °C`
        return number(value,2)
    }
    const pathSegments = (samples, definition, width, height) => {
        const valid = samples.map((sample,index) => ({sample,index,value:metricValue(sample,definition)})).filter(item => Number.isFinite(Number(item.value)) && Number.isFinite(Number(item.sample.x)))
        if (valid.length < 2) return {segments:[],min:null,max:null}
        const xs = valid.map(item => Number(item.sample.x))
        const values = valid.map(item => Number(item.value)).sort((a,b)=>a-b)
        const minX = Math.min(...xs)
        const maxX = Math.max(...xs)
        const percentile = ratio => values[Math.min(values.length-1,Math.max(0,Math.round((values.length-1)*ratio)))]
        const rawMin = values[0], rawMax = values.at(-1)
        let min = values.length >= 8 ? percentile(.03) : rawMin
        let max = values.length >= 8 ? percentile(.97) : rawMax
        const naturalSpan = Math.max(0,max-min)
        const minimumSpan = definition.id === 'pace' ? (definition.unit === 's_per_100m' ? 20 : 90) : Math.max(1,Math.abs((min+max)/2)*.08)
        if(naturalSpan < minimumSpan){const center=(min+max)/2;min=center-minimumSpan/2;max=center+minimumSpan/2}
        const padding=Math.max(definition.id==='pace'?(definition.unit === 's_per_100m' ? 2 : 8):.5,(max-min)*.08)
        min-=padding;max+=padding
        const rangeX = Math.max(maxX-minX,1)
        const rangeY = Math.max(max-min,0.000001)
        const padX = 8
        const padY = 10
        const groups = []
        let current = []
        valid.forEach(item => {
            if (item.sample.gap_before_ms && current.length) {
                groups.push(current)
                current=[]
            }
            const ratio = Math.max(0,Math.min(1,(Number(item.value)-min)/rangeY))
            const visual = definition.invert ? ratio : 1-ratio
            const x = padX + ((Number(item.sample.x)-minX)/rangeX)*(width-padX*2)
            const y = padY + visual*(height-padY*2)
            current.push(`${x.toFixed(2)},${y.toFixed(2)}`)
        })
        if (current.length) groups.push(current)
        return {segments:groups,min,max}
    }
    const chartHtml = (definition, samples, primary = false) => {
        const width=900
        const height=primary?180:110
        const path=pathSegments(samples,definition,width,height)
        if (!path.segments.length) return ''
        return `<article class="activity-v3-chart${primary?' is-primary':''}" data-chart-metric="${definition.id}"><header><div><strong>${escapeHtml(definition.label)}</strong><small>${escapeHtml(metricFormat(path.min,definition))} – ${escapeHtml(metricFormat(path.max,definition))}</small></div></header><div class="activity-v3-chart-surface" data-chart-surface><svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" role="img" aria-label="${escapeHtml(`${definition.label}: ${metricFormat(path.min,definition)} a ${metricFormat(path.max,definition)}`)}">${path.segments.map(points => `<polyline points="${points.join(' ')}" />`).join('')}<line x1="0" y1="0" x2="0" y2="${height}" data-chart-cursor hidden /></svg></div></article>`
    }
    const selectedMetricIds = (state, definitions) => {
        const available = new Set(definitions.map(item => item.id))
        const selected = Array.from(state.chartMetrics || []).filter(id => available.has(id))
        if (selected.length) return selected
        return definitions.slice(0,4).map(item => item.id)
    }
    const chartsMarkup = (state, data) => {
        const definitions = metricDefinitions(data)
        const selected = definitions.map(def => def.id)
        state.chartMetrics = new Set(selected)
        if (!definitions.length) return '<div class="activity-v3-empty">Nenhum dado contínuo disponível para gráficos nesta atividade.</div>'
        const visible = definitions
        const charts = visible.map((def,index) => chartHtml(def,data.samples || [],index===0)).join('')
        const distanceAvailable = (data.available_streams || []).includes('distance')
        const axisControls = distanceAvailable ? `<div class="activity-v3-axis" role="group" aria-label="Eixo dos gráficos"><button type="button" data-chart-axis="distance" class="${data.axis==='distance'?'is-active':''}">Distância</button><button type="button" data-chart-axis="time" class="${data.axis==='time'?'is-active':''}">Tempo</button></div>` : `<div class="activity-v3-axis"><button type="button" data-chart-axis="time" class="is-active" disabled>Tempo</button></div>`
        return `<div class="activity-v3-chart-tools">${axisControls}</div><div class="activity-v3-chart-tooltip" data-chart-tooltip><strong>Mova o cursor sobre um gráfico</strong><span>As séries usam o mesmo eixo.</span></div><div class="activity-v3-chart-list" data-chart-list>${charts || '<div class="activity-v3-empty">Nenhum dado contínuo disponível para gráficos nesta atividade.</div>'}</div>`
    }
    const nearestSample = (samples, ratio) => {
        if (!samples.length) return null
        const min = Number(samples[0]?.x)
        const max = Number(samples[samples.length-1]?.x)
        if (!Number.isFinite(min) || !Number.isFinite(max)) return samples[0]
        const target=min+(max-min)*Math.max(0,Math.min(1,ratio))
        let low=0
        let high=samples.length-1
        while(low<high){const mid=Math.floor((low+high)/2); if(Number(samples[mid].x)<target) low=mid+1; else high=mid}
        if(low>0 && Math.abs(Number(samples[low-1].x)-target)<Math.abs(Number(samples[low].x)-target)) return samples[low-1]
        return samples[low]
    }
    const tooltipHtml = (sample, definitions, axis) => {
        if (!sample) return '<strong>Sem ponto</strong>'
        const head = axis === 'distance' ? `${distance(sample.distance_m)} · ${elapsed(sample.elapsed_ms)}` : `${elapsed(sample.elapsed_ms)} · ${distance(sample.distance_m)}`
        const rows = definitions.map(def => {
            const value=metricValue(sample,def)
            return Number.isFinite(Number(value)) ? `<span><b>${escapeHtml(def.label)}</b><strong>${escapeHtml(metricFormat(value,def))}</strong></span>` : ''
        }).join('')
        return `<strong>${escapeHtml(head)}</strong><div>${rows}</div>`
    }
    const bindCharts = (state, panel, data) => {
        state.streamData=data
        const definitions=metricDefinitions(data)
        const enabled=()=>new Set(definitions.map(def=>def.id))
        const updateCursor=(event,surface)=>{
            const rect=surface.getBoundingClientRect()
            if(rect.width<=0)return
            const ratio=(event.clientX-rect.left)/rect.width
            const sample=nearestSample(data.cursor_samples||data.samples||[],ratio)
            const active=definitions.filter(def=>enabled().has(def.id))
            const tooltip=panel.querySelector('[data-chart-tooltip]')
            if(tooltip) tooltip.innerHTML=tooltipHtml(sample,active,data.axis)
            const x=Math.max(0,Math.min(1,ratio))*900
            panel.querySelectorAll('[data-chart-cursor]').forEach(line=>{line.hidden=false;line.setAttribute('x1',String(x));line.setAttribute('x2',String(x))})
        }
        const bindSurfaces=()=>panel.querySelectorAll('[data-chart-surface]').forEach(surface=>{
            surface.onpointerdown=event=>{surface.setPointerCapture?.(event.pointerId);updateCursor(event,surface)}
            surface.onpointermove=event=>updateCursor(event,surface)
            surface.onpointerleave=()=>panel.querySelectorAll('[data-chart-cursor]').forEach(line=>{line.hidden=true})
        })
        panel.querySelectorAll('[data-chart-axis]').forEach(button=>button.addEventListener('click',async()=>{
            const axis=button.dataset.chartAxis
            if(axis===data.axis||button.disabled)return
            state.chartMetrics=enabled()
            await loadCharts(state,panel,axis,{force:false})
        }))
        bindSurfaces()
        const breaks=(data.samples||[]).filter(sample=>Number(sample.gap_before_ms)>0 && Number.isInteger(Number(sample.route_point_index))).map(sample=>Number(sample.route_point_index))
        if(breaks.length) state.mapController?.setBreakIndices?.(breaks)
    }
    const chartsError = (panel, message) => {
        panel.innerHTML=`<div class="activity-v3-error"><strong>Não foi possível carregar os gráficos.</strong><span>${escapeHtml(message||'Tente novamente.')}</span><button type="button" class="activity-secondary-button" data-retry-tab="charts">Tentar novamente</button></div>`
    }
    const loadCharts = async (state,panel,axis='distance',{force=false}={}) => {
        const available=state.activity.stream_capabilities?.available_streams||[]
        let resolvedAxis=axis
        if(axis==='distance' && !available.includes('distance')) resolvedAxis='time'
        const cacheKey=`streams:${resolvedAxis}:medium`
        panel.innerHTML='<div class="activity-v3-lazy"><span></span><strong>Carregando gráficos…</strong></div>'
        try {
            const streams=available.filter(value=>['pace','speed','heart_rate','altitude','elevation','cadence','power','temperature'].includes(value)).join(',')
            const data=!force&&state.cache.has(cacheKey)?state.cache.get(cacheKey):await requestData(state,'charts',`/api/atividade-streams.php?id=${encodeURIComponent(state.activity.id)}&axis=${resolvedAxis}&resolution=medium&streams=${encodeURIComponent(streams)}`)
            state.cache.set(cacheKey,data)
            if(!metricDefinitions(data).length || !(data.samples||[]).some(sample=>metricDefinitions(data).some(def=>Number.isFinite(Number(metricValue(sample,def)))))) {
                panel.innerHTML='<div class="activity-v3-empty">Nenhum dado contínuo disponível para gráficos nesta atividade.</div>'
                return 'empty'
            }
            panel.innerHTML=chartsMarkup(state,data)
            bindCharts(state,panel,data)
            return 'loaded'
        } catch(error) {
            if(error?.name==='AbortError' && state.destroyed) return 'idle'
            chartsError(panel,error?.message)
            return 'error'
        }
    }
    const splitTable = data => {
        const rows=Array.isArray(data?.data)?data.data:[]
        if(!rows.length)return `<div class="activity-v3-empty">${escapeHtml(t('activity.detail_no_splits','Sem trechos para esta distância.'))}</div>`
        const speedMode=String(data?.sport?.derived_metric||'')==='velocidade_kmh'
        const performanceLabel=speedMode ? t('activity.speed','Velocidade') : t('activity.pace','Ritmo')
        const performance=row=>speedMode?(row.speed_kmh!==null?speed(row.speed_kmh):'—'):(row.pace_s_per_km!==null?pace(row.pace_s_per_km):'—')
        return `<div class="activity-v3-table-wrap"><table class="activity-v3-table"><thead><tr><th>${escapeHtml(t('activity.segment','Trecho'))}</th><th>${escapeHtml(t('activity.summary.distance','Distância'))}</th><th>${escapeHtml(t('activity.summary.time','Tempo'))}</th><th>${performanceLabel}</th><th>${escapeHtml(t('activity.detail_avg_hr','FC méd.'))}</th><th>${escapeHtml(t('activity.detail_max_hr','FC máx.'))}</th><th>${escapeHtml(t('activity.detail_cadence','Cadência'))}</th></tr></thead><tbody>${rows.map(row=>`<tr><th>${escapeHtml(row.index)}${row.partial?'*':''}</th><td>${escapeHtml(distance(row.distance_m))}</td><td>${escapeHtml(duration(row.moving_duration_s ?? row.elapsed_duration_s))}</td><td>${escapeHtml(performance(row))}</td><td>${row.heart_rate_avg_bpm!==null?`${escapeHtml(number(row.heart_rate_avg_bpm,0))} bpm`:'—'}</td><td>${row.heart_rate_max_bpm!==null?`${escapeHtml(number(row.heart_rate_max_bpm,0))} bpm`:'—'}</td><td>${row.cadence_avg!==null?escapeHtml(number(row.cadence_avg,0)):'—'}</td></tr>`).join('')}</tbody></table></div>${rows.some(row=>row.partial)?`<small class="activity-v3-table-note">* ${escapeHtml(t('activity.detail_partial_split','Trecho parcial no final da atividade.'))}</small>`:''}`
    }
    const loadSplits = async (state,panel,distanceM=1000) => {
        panel.innerHTML=`<div class="activity-v3-lazy"><span></span><strong>${escapeHtml(t('activity.detail_calculating_splits','Calculando trechos…'))}</strong></div>`
        try {
            const data=await requestData(state,'splits',`/api/atividade-splits.php?id=${encodeURIComponent(state.activity.id)}&distance_m=${encodeURIComponent(distanceM)}`)
            panel.innerHTML=`<div class="activity-v3-split-tools"><label><span>${escapeHtml(t('activity.splits.distance','Distância por trecho'))}</span><span class="activity-v3-split-distance-field"><input type="number" min="100" max="100000" step="100" value="${escapeHtml(distanceM)}" data-split-distance-value><small>${escapeHtml(t('activity.splits.meters','m'))}</small></span></label><div class="activity-v3-split-presets" role="group" aria-label="${escapeHtml(t('activity.splits.quick','Distâncias rápidas'))}"><button type="button" data-split-preset="500">500 m</button><button type="button" data-split-preset="1000">1 km</button><button type="button" data-split-preset="5000">5 km</button></div><button type="button" class="activity-secondary-button" data-split-apply>${escapeHtml(t('common.apply','Aplicar'))}</button></div><div data-split-table>${splitTable(data)}</div>`
            const input=panel.querySelector('[data-split-distance-value]')
            const apply=value=>{
                const clean=Math.max(100,Math.min(100000,Math.round(Number(value))))
                if(Number.isFinite(clean)) loadSplits(state,panel,clean)
            }
            panel.querySelectorAll('[data-split-preset]').forEach(button=>button.addEventListener('click',()=>apply(button.dataset.splitPreset)))
            panel.querySelector('[data-split-apply]')?.addEventListener('click',()=>apply(input?.value))
            input?.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();apply(input.value)}})
            return 'loaded'
        } catch(error) {
            panel.innerHTML=`<div class="activity-v3-error"><strong>${escapeHtml(t('activity.detail_splits_error','Não foi possível carregar os trechos.'))}</strong><span>${escapeHtml(error.message)}</span><button type="button" class="activity-secondary-button" data-retry-tab="splits">Tentar novamente</button></div>`
            return 'error'
        }
    }
    const lapsTable = data => {
        const rows=Array.isArray(data?.data)?data.data:[]
        if(!rows.length)return '<div class="activity-v3-empty">Nenhuma volta manual registrada.</div>'
        const speedMode=String(data?.sport?.derived_metric||'')==='velocidade_kmh'
        const performanceLabel=speedMode ? t('activity.speed','Velocidade') : t('activity.pace','Ritmo')
        const performance=row=>speedMode?(row.speed_kmh!==null?speed(row.speed_kmh):'—'):(row.pace_s_per_km!==null?pace(row.pace_s_per_km):'—')
        return `<div class="activity-v3-table-wrap"><table class="activity-v3-table"><thead><tr><th>${escapeHtml(t('activity.detail_lap','Volta'))}</th><th>${escapeHtml(t('activity.summary.distance','Distância'))}</th><th>${escapeHtml(t('activity.summary.time','Tempo'))}</th><th>${performanceLabel}</th><th>${escapeHtml(t('activity.detail_avg_hr','FC méd.'))}</th><th>${escapeHtml(t('activity.filter.source','Origem'))}</th></tr></thead><tbody>${rows.map(row=>`<tr><th>${escapeHtml(row.order)}</th><td>${escapeHtml(distance(row.distance_m))}</td><td>${escapeHtml(duration(row.moving_duration_s ?? row.elapsed_duration_s))}</td><td>${escapeHtml(performance(row))}</td><td>${row.heart_rate_avg_bpm!==null?`${escapeHtml(number(row.heart_rate_avg_bpm,0))} bpm`:'—'}</td><td>${escapeHtml(row.origin==='manual'?'Manual':row.origin==='import'?'Importada':row.origin)}</td></tr>`).join('')}</tbody></table></div>`
    }
    const loadLaps = async (state,panel) => {
        try {
            const data=await requestData(state,'laps',`/api/atividade-laps.php?id=${encodeURIComponent(state.activity.id)}`)
            panel.innerHTML=lapsTable(data)
            return 'loaded'
        } catch(error) {
            panel.innerHTML=`<div class="activity-v3-error"><strong>Não foi possível carregar as voltas.</strong><span>${escapeHtml(error.message)}</span><button type="button" class="activity-secondary-button" data-retry-tab="laps">Tentar novamente</button></div>`
            return 'error'
        }
    }
    const zoneBlock = (title,distribution,unit) => {
        if(!distribution?.zones?.length)return ''
        const heading=`<div class="activity-v3-section-head"><div><span>${escapeHtml(title)}</span><strong>${escapeHtml(distribution.profile?.name || 'Perfil configurado')}</strong></div></div>`
        if(!(Number(distribution.observed_time_s)>0)) {
            const message=distribution.status==='outside_profile'
                ? t('zones.outside_profile','As amostras ficaram fora das faixas do perfil.')
                : t('zones.insufficient_data','Amostras insuficientes para calcular o tempo nestas zonas.')
            return `<section class="activity-v3-zone-block">${heading}<p class="activity-v3-notes">${escapeHtml(message)}</p></section>`
        }
        return `<section class="activity-v3-zone-block">${heading}<div class="activity-v3-zones">${distribution.zones.map(zone=>`<div><span><b>${escapeHtml(zone.code || zone.label || t('zones.zone','Zona'))}</b><small>${escapeHtml(duration(zone.time_s || 0))}${zone.distance_m?` · ${escapeHtml(distance(zone.distance_m))}`:''}</small></span><i><em style="width:${Math.max(0,Math.min(100,Number(zone.percentage)||0))}%"></em></i><strong>${escapeHtml(number(zone.percentage,1))}%</strong></div>`).join('')}</div>${unit?`<small class="activity-v3-zone-unit">${escapeHtml(t('zones.profile_unit','Unidade do perfil: {unit}',{unit}))}</small>`:''}</section>`
    }
    const getAnalysis = state => {
        if(!state.analysisPromise) state.analysisPromise=requestData(state,'analysis',`/api/atividade-analysis.php?id=${encodeURIComponent(state.activity.id)}`).catch(error=>{state.analysisPromise=null;throw error})
        return state.analysisPromise
    }
    const getPlannedActual = state => {
        if(!state.plannedActualPromise) state.plannedActualPromise=requestData(state,'planned-actual',`/api/atividade-planned-actual.php?id=${encodeURIComponent(state.activity.id)}`).catch(error=>{state.plannedActualPromise=null;throw error})
        return state.plannedActualPromise
    }
    const loadZones = async (state,panel) => {
        try {
            const analysis=await getAnalysis(state)
            const hr=zoneBlock(t('zones.heart_rate','Zonas de frequência cardíaca'),analysis.heart_rate_zones ?? analysis.heart_rate?.zones,'bpm')
            const paceZones=zoneBlock(t('zones.pace','Zonas de ritmo'),analysis.pace_zones,'s/km')
            panel.innerHTML=hr+paceZones ? `<div class="activity-v3-zone-actions"><button type="button" class="activity-secondary-button" data-zones-help>ⓘ ${escapeHtml(t('zones.help_title','Como funcionam as zonas?'))}</button><a class="activity-secondary-button" href="/user/zonas.php?return_to=${encodeURIComponent(location.pathname + location.search)}">${escapeHtml(t('zones.configure','Configurar zonas'))}</a></div>${hr}${paceZones}` : `<div class="activity-v3-empty"><strong>${escapeHtml(t('zones.no_profile','Nenhum perfil de zonas configurado.'))}</strong><span>${escapeHtml(t('zones.setup_help','Configure limites manuais para analisar a distribuição desta atividade.'))}</span><a class="activity-primary-action" href="/user/zonas.php?return_to=${encodeURIComponent(location.pathname + location.search)}">${escapeHtml(t('zones.configure','Configurar zonas'))}</a></div>`
            panel.querySelector('[data-zones-help]')?.addEventListener('click',event=>{
                const trigger=event.currentTarget
                const dialog=document.createElement('dialog')
                dialog.className='activity-v3-zones-help'
                dialog.innerHTML=`<form method="dialog"><header><strong>${escapeHtml(t('zones.help_title','Como funcionam as zonas?'))}</strong><button aria-label="${escapeHtml(t('common.close','Fechar'))}">×</button></header><p>${escapeHtml(t('zones.help_one','Zonas agrupam intensidade em faixas configuradas.'))}</p><p>${escapeHtml(t('zones.help_two','Podem existir perfis de frequência cardíaca e pace conforme os dados disponíveis.'))}</p><p>${escapeHtml(t('zones.help_three','O StrideBR usa os limites configurados por você. Alterar o perfil pode mudar a distribuição exibida.'))}</p><button class="activity-primary-action">${escapeHtml(t('common.close','Fechar'))}</button></form>`
                document.body.appendChild(dialog); dialog.addEventListener('close',()=>{dialog.remove();trigger.focus()}); dialog.showModal()
            })
            return hr+paceZones ? 'loaded' : 'empty'
        } catch(error) {
            panel.innerHTML=`<div class="activity-v3-error"><strong>${escapeHtml(t('zones.load_error','Não foi possível carregar as zonas.'))}</strong><span>${escapeHtml(error.message)}</span><button type="button" class="activity-secondary-button" data-retry-tab="zones">${escapeHtml(t('common.try_again','Tentar novamente'))}</button></div>`
            return 'error'
        }
    }
    const findingText = finding => ({negative_split:t('activity.analysis.negative_split','Você completou a segunda metade mais rápido que a primeira.'),positive_split:t('activity.analysis.positive_split','A segunda metade foi mais lenta que a primeira.'),even:t('activity.analysis.even','As duas metades tiveram ritmo semelhante.'),strong_finish:t('activity.analysis.strong_finish','Os últimos 10% foram mais rápidos que o trecho anterior.'),pace_variability_high:t('activity.analysis.pace_variability_high','O ritmo variou bastante ao longo da atividade.'),heart_rate_drift_detected:t('activity.analysis.heart_rate_drift_detected','A relação entre ritmo e frequência cardíaca mudou ao longo da atividade.')}[finding?.code] || '')
    const findingDetail = finding => {
        const values=finding?.supporting_values||{}
        if(['negative_split','positive_split','even'].includes(finding?.code)) return t('activity.analysis.halves_context','Comparação por distância entre as duas metades.')
        if(finding?.code==='strong_finish') return t('activity.analysis.finish_context','Compara os últimos 10% com os 20% anteriores.')
        if(finding?.code==='pace_variability_high' && Number.isFinite(Number(values.variability_percent))) return t('activity.analysis.variability_context',`Variação do ritmo: ${percent(values.variability_percent)}.`,{value:percent(values.variability_percent)})
        if(finding?.code==='heart_rate_drift_detected' && Number.isFinite(Number(values.decoupling_percent))) return t('activity.analysis.drift_context',`Mudança da relação ritmo/FC entre as metades: ${percent(values.decoupling_percent)}.`,{value:percent(values.decoupling_percent)})
        return ''
    }
    const analysisMetric = (label,value) => value && value!=='—' ? `<div><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>` : ''
    const analysisHtml = analysis => {
        const p=analysis.pacing
        const hr=analysis.heart_rate
        const cadence=analysis.cadence
        const performanceUnit=p?.unit
        const metrics=[]
        if(p){metrics.push(['Média',formatPerformance(p.average,performanceUnit)],['Mediana',formatPerformance(p.median,performanceUnit)],['Primeira metade',formatPerformance(p.first_half,performanceUnit)],['Segunda metade',formatPerformance(p.second_half,performanceUnit)],['Variação',percent(p.variability_percent)],['Últimos 10%',formatPerformance(p.finish?.last_10_percent,performanceUnit)])}
        if(hr){metrics.push(['FC média',`${number(hr.average_bpm,0)} bpm`],['FC máxima',`${number(hr.max_bpm,0)} bpm`],['Cobertura FC',percent(hr.coverage_percent)])}
        if(cadence){metrics.push(['Cadência média',`${number(cadence.average,0)} ${cadence.unit}`])}
        const findings=(analysis.findings||[]).map(item=>{const text=findingText(item);const detail=findingDetail(item);return text?`<article><strong>${escapeHtml(text)}</strong>${detail?`<small>${escapeHtml(detail)}</small>`:''}</article>`:''}).join('')
        const efforts=(analysis.best_efforts||[]).map(item=>`<div><span>${escapeHtml(item.label)}</span><strong>${escapeHtml(duration(item.duration_s))}</strong><small>${escapeHtml(pace(item.pace_s_per_km))}</small></div>`).join('')
        const drift=hr?.decoupling ? `<section class="activity-v3-section"><div class="activity-v3-section-head"><div><span>${escapeHtml(t('activity.detail_heart_drift', 'Deriva cardíaca'))}</span><strong>${escapeHtml(percent(hr.decoupling.decoupling_percent))}</strong></div></div><p class="activity-v3-notes">Mede a mudança da relação entre velocidade e frequência cardíaca entre as duas metades. É uma métrica esportiva, não médica.</p></section>` : ''
        return `${p ? `<section class="activity-v3-analysis-hero"><span>Padrão de ritmo</span><strong>${escapeHtml(({negative_split:t('home.pacer_strategy_negative_split','Segunda metade mais rápida'),positive_split:t('home.pacer_strategy_positive_split','Primeira metade mais rápida'),even:t('home.pacer_strategy_even','Ritmo constante'),insufficient_data:t('activity.detail_insufficient_data','Dados insuficientes')}[p.pattern]||p.pattern))}</strong>${Number.isFinite(Number(p.difference_percent))?`<small>${escapeHtml(percent(p.difference_percent))} entre as metades</small>`:''}</section>`:''}<section class="activity-v3-section"><div class="activity-v3-analysis-grid">${metrics.map(([label,value])=>analysisMetric(label,value)).join('')}</div></section>${findings?`<section class="activity-v3-section"><div class="activity-v3-section-head"><div><span>Leituras da atividade</span></div></div><div class="activity-v3-findings">${findings}</div></section>`:''}${efforts?`<section class="activity-v3-section"><div class="activity-v3-section-head"><div><span>Melhores trechos desta atividade</span></div></div><div class="activity-v3-best-efforts">${efforts}</div></section>`:''}${drift}`
    }
    const targetLabel = target => {
        if(!target)return '—'
        const values=[target.min,target.max].filter(value=>Number.isFinite(Number(value)))
        if(!values.length)return '—'
        const format=value=>target.unit==='s_per_km'?pace(value):target.unit==='km_h'?speed(value):target.unit==='bpm'?`${number(value,0)} bpm`:target.unit==='s'?duration(value):target.unit==='m'?distance(value):number(value,1)
        return values.length===1?format(values[0]):`${format(values[0])} – ${format(values[1])}`
    }
    const plannedActualHtml = data => {
        const steps=Array.isArray(data?.steps)?data.steps:[]
        if(!steps.length)return ''
        return `<section class="activity-v3-section activity-v3-planned-actual"><div class="activity-v3-section-head"><div><span>Planejado × realizado</span><strong>${escapeHtml(`${data.comparable_steps||0} de ${steps.length} blocos comparáveis`)}</strong></div></div><div class="activity-v3-table-wrap"><table class="activity-v3-table"><thead><tr><th>Bloco</th><th>Planejado</th><th>Realizado</th><th>Alvo</th><th>Resultado</th></tr></thead><tbody>${steps.map(step=>{const planned=[step.planned_distance_m?distance(step.planned_distance_m):'',step.planned_duration_s?duration(step.planned_duration_s):''].filter(Boolean).join(' · ')||'—';const actual=step.actual;const actualText=actual?[actual.distance_m?distance(actual.distance_m):'',actual.moving_duration_s?duration(actual.moving_duration_s):'',Number(actual.pace_s_per_km)>0?pace(actual.pace_s_per_km):'',Number(actual.speed_kmh)>0?speed(actual.speed_kmh):''].filter(Boolean).join(' · '):'—';const comparison=step.target_comparison;const result=comparison?.within_target===true?'Dentro da faixa':comparison?.within_target===false?'Fora da faixa':'—';const repetition=Number(step.repeat_count)>1?` ${step.repeat_index}/${step.repeat_count}`:'';return `<tr><th><span>${escapeHtml(step.name||step.type)}${escapeHtml(repetition)}</span><small>${escapeHtml(({warmup:'Aquecimento',work:'Trabalho',recovery:'Recuperação',cooldown:'Desaquecimento',interval_group:'Intervalo'}[step.type]||step.type))}</small></th><td>${escapeHtml(planned)}</td><td>${escapeHtml(actualText)}</td><td>${escapeHtml(targetLabel(step.target))}</td><td>${escapeHtml(result)}</td></tr>`}).join('')}</tbody></table></div><small class="activity-v3-table-note">Blocos sem duração ou distância delimitável não recebem métricas realizadas.</small></section>`
    }
    const loadAnalysis = async (state,panel) => {
        const [analysisResult,plannedResult]=await Promise.allSettled([getAnalysis(state),getPlannedActual(state)])
        if(analysisResult.status==='rejected') {
            panel.innerHTML=`<div class="activity-v3-error"><strong>Não foi possível carregar a análise.</strong><span>${escapeHtml(analysisResult.reason?.message||'Tente novamente.')}</span><button type="button" class="activity-secondary-button" data-retry-tab="analysis">Tentar novamente</button></div>`
            return 'error'
        }
        panel.innerHTML=analysisHtml(analysisResult.value)+(plannedResult.status==='fulfilled'?plannedActualHtml(plannedResult.value):'')
        return 'loaded'
    }
    const activateTab = async (state,id,{force=false}={}) => {
        const exists=state.root.querySelector(`[data-activity-v3-panel="${CSS.escape(id)}"]`)
        if(!exists)return
        state.root.querySelectorAll('[data-activity-v3-tab]').forEach(button=>{
            const active=button.dataset.activityV3Tab===id
            button.setAttribute('aria-selected',active?'true':'false')
            button.tabIndex=active?0:-1
        })
        state.root.querySelectorAll('[data-activity-v3-panel]').forEach(panel=>{panel.hidden=panel.dataset.activityV3Panel!==id})
        const panel=exists
        if(!panel)return
        state.activeTab=id
        const url=new URL(window.location.href)
        if(id==='summary')url.searchParams.delete('tab');else url.searchParams.set('tab',id)
        history.replaceState({...history.state,activityTab:id},'',`${url.pathname}${url.search}${url.hash}`)
        const status=state.tabStates.get(id)||'idle'
        if(!force && (status==='loading'||status==='loaded'||status==='empty'))return
        state.tabStates.set(id,'loading')
        if(!panel.hasChildNodes() || force) {
            const label = id === 'zones' ? t('common.loading','Carregando…')
                : `Carregando ${id==='charts'?'gráficos':id==='splits'?'splits':id==='laps'?'voltas':'análise'}…`
            panel.innerHTML=`<div class="activity-v3-lazy"><span></span><strong>${escapeHtml(label)}</strong></div>`
        }
        let result='loaded'
        if(id==='charts')result=await loadCharts(state,panel,state.streamData?.axis||'distance',{force})
        if(id==='splits')result=await loadSplits(state,panel,1000)
        if(id==='laps')result=await loadLaps(state,panel)
        if(id==='zones')result=await loadZones(state,panel)
        if(id==='analysis')result=await loadAnalysis(state,panel)
        state.tabStates.set(id,result||'loaded')
        panel.querySelectorAll('[data-retry-tab]').forEach(button=>button.addEventListener('click',()=>activateTab(state,button.dataset.retryTab,{force:true})))
    }
    const mountMap = async state => {
        const element = state.root.querySelector('[data-activity-v3-map]')
        const status = state.root.querySelector('[data-activity-v3-map-status]')
        const routes = routeCollections(state.activity)
        if (!element || !routes.length) return
        const mount = async () => {
            if (!element.isConnected || element.clientWidth <= 0 || element.clientHeight <= 0) return
            state.visibilityObserver?.disconnect?.()
            state.visibilityObserver = null
            try {
                state.mapController = await window.StrideBRWebMap?.mountMany?.(element, routes, {controls:true,maxZoom:17})
                if (status) status.hidden = true
            } catch (error) {
                if (status) {
                    status.hidden = false
                    status.textContent = 'Mapa indisponível. A rota continua disponível nos dados da atividade.'
                }
            }
        }
        if (window.IntersectionObserver) {
            state.visibilityObserver = new IntersectionObserver(entries => {
                if (entries.some(entry => entry.isIntersecting)) mount()
            }, {threshold: .01})
            state.visibilityObserver.observe(element)
            return
        }
        await mount()
    }
    const bindParticipants = (content, activity, mode) => {
        const section=content.querySelector('.activity-v3-participants')
        if(!section||mode!=='detail')return
        const page=document.querySelector('[data-activities-page]')
        const request=async(action,userId='')=>{
            const body=new URLSearchParams({id:String(activity.id||''),action,csrf_token:page?.dataset.csrfToken||''})
            if(userId)body.set('user_id',userId)
            const response=await fetch('/api/atividade-participantes.php',{method:'POST',headers:{Accept:'application/json','Content-Type':'application/x-www-form-urlencoded;charset=UTF-8'},credentials:'same-origin',body})
            const data=await response.json().catch(()=>null)
            if(!response.ok||!data?.ok)throw new Error(data?.error||t('activity.participants.update_failed', 'Não foi possível enviar o convite.'))
            const latest=await fetchJson(`/api/atividade-participantes.php?id=${encodeURIComponent(activity.id)}`)
            activity.participants=latest
            render({content,activity,mode})
        }
        section.querySelector('[data-shared-add]')?.addEventListener('click',()=>{
            const people=activity.participants?.eligible_friends||[]
            const dialog=document.createElement('dialog')
            dialog.className='activity-v3-participant-dialog'
            dialog.innerHTML=`<form method="dialog"><header><strong>${escapeHtml(t('activity.participants.add', 'Adicionar participante'))}</strong><button aria-label="${escapeHtml(t('common.close', 'Fechar'))}">×</button></header><label>${escapeHtml(t('activity.participants.search', 'Buscar amigos'))}<input type="search" data-shared-search autofocus></label><div data-shared-people>${people.map(person=>`<button type="button" data-shared-invite="${escapeHtml(person.user_id)}"><span>${escapeHtml(person.name)}</span><small>@${escapeHtml(person.username)}</small><b>${escapeHtml(t('common.add', 'Adicionar'))}</b></button>`).join('')||`<p>${escapeHtml(t('activity.participants.no_friends', 'Nenhum amigo disponível.'))}</p>`}</div></form>`
            document.body.appendChild(dialog);dialog.showModal()
            const filter=dialog.querySelector('[data-shared-search]'),list=dialog.querySelector('[data-shared-people]')
            filter?.addEventListener('input',()=>{const term=String(filter.value||'').toLocaleLowerCase(window.StrideBRI18n?.locale || undefined);list.querySelectorAll('[data-shared-invite]').forEach(button=>{button.hidden=!button.textContent.toLocaleLowerCase(window.StrideBRI18n?.locale || undefined).includes(term)})})
            dialog.addEventListener('close',()=>dialog.remove())
            dialog.querySelectorAll('[data-shared-invite]').forEach(button=>button.addEventListener('click',async()=>{button.disabled=true;try{await request('invite',button.dataset.sharedInvite||'');dialog.close()}catch(error){button.disabled=false;window.StrideBRUI?.notify?.(error.message,'error')}}))
        })
        section.querySelectorAll('[data-shared-respond]').forEach(button=>button.addEventListener('click',async()=>{button.disabled=true;try{await request(button.dataset.sharedRespond||'decline')}catch(error){button.disabled=false;window.StrideBRUI?.notify?.(error.message,'error')}}))
        section.querySelector('[data-shared-leave]')?.addEventListener('click',async button=>{button.currentTarget.disabled=true;try{await request('remove')}catch(error){button.currentTarget.disabled=false;window.StrideBRUI?.notify?.(error.message,'error')}})
        section.querySelectorAll('[data-shared-remove]').forEach(button=>button.addEventListener('click',async()=>{
            button.disabled=true
            try { await request('remove', String(button.dataset.sharedRemove || '')) }
            catch(error) { button.disabled=false; window.StrideBRUI?.notify?.(error.message,'error') }
        }))
    }
    const destroy = content => {
        const state = states.get(content)
        if (!state) return
        state.destroyed=true
        state.visibilityObserver?.disconnect?.()
        state.mapController?.destroy?.()
        state.controllers.forEach(controller=>controller.abort())
        state.controllers.clear()
        states.delete(content)
    }
    const render = ({content,activity,mode = 'preview'}) => {
        if (!content || !activity) return false
        destroy(content)
        content.innerHTML = shellHtml(activity, mode)
        content.hidden = false
        const root = content.querySelector('[data-activity-v3]')
        if (!root) return false
        if (mode === 'detail') {
            bindStatsToggle(content,activity)
            bindRouteSave(content,activity)
            bindParticipants(content,activity,mode)
        }
        const state = {root,activity,mode,tabStates:new Map(mode === 'detail' ? [['summary','loaded']] : []),controllers:new Map(),cache:new Map(),chartMetrics:new Set(),analysisPromise:null,plannedActualPromise:null,mapController:null,visibilityObserver:null,streamData:null,destroyed:false,activeTab:'summary'}
        states.set(content,state)
        if (mode === 'detail') {
            root.querySelectorAll('[data-activity-v3-tab]').forEach(button => {
                button.addEventListener('click', () => activateTab(state,button.dataset.activityV3Tab))
                button.addEventListener('keydown',event=>{
                    if(!['ArrowLeft','ArrowRight'].includes(event.key))return
                    const tabs=Array.from(root.querySelectorAll('[data-activity-v3-tab]'))
                    const index=tabs.indexOf(button)
                    const next=event.key==='ArrowRight'?(index+1)%tabs.length:(index-1+tabs.length)%tabs.length
                    event.preventDefault()
                    tabs[next]?.focus()
                    tabs[next]?.click()
                })
            })
            const requestedTab=new URL(window.location.href).searchParams.get('tab')||'summary'
            if(requestedTab!=='summary'&&root.querySelector(`[data-activity-v3-panel="${CSS.escape(requestedTab)}"]`)) requestAnimationFrame(()=>activateTab(state,requestedTab))
        }
        requestAnimationFrame(() => mountMap(state))
        return true
    }
    window.StrideBRActivityDetailV3=Object.freeze({render,destroy,sourceLabel})
})()
