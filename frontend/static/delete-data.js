(() => {
    const form = document.querySelector('.data-delete')
    const handle = form.querySelector('button')
    let drag = null

    function reset() {
        drag = null
        form.classList.remove('dragging')
        handle.style.transform = ''
    }

    function submit() {
        if (handle.disabled) return
        drag = null
        handle.disabled = true
        form.elements.confirmation.value = 'DELETE'
        form.requestSubmit()
    }

    handle.disabled = false
    handle.addEventListener('pointerdown', event => {
        if (drag || !event.isPrimary || event.button !== 0 || handle.disabled) return
        const track = form.getBoundingClientRect()
        const thumb = handle.getBoundingClientRect()
        const distance = track.width - thumb.width - 10
        if (distance <= 0 || thumb.left > track.left + 6) return
        handle.setPointerCapture(event.pointerId)
        drag = { id: event.pointerId, start: event.clientX, distance }
        form.classList.add('dragging')
    })

    handle.addEventListener('pointermove', event => {
        if (drag?.id !== event.pointerId) return
        const offset = Math.min(drag.distance, Math.max(0, event.clientX - drag.start))
        handle.style.transform = `translateX(${offset}px)`
    })

    handle.addEventListener('pointerup', event => {
        if (drag?.id !== event.pointerId) return
        if (event.clientX - drag.start >= drag.distance) submit()
        else reset()
    })

    for (const type of ['pointercancel', 'lostpointercapture']) {
        handle.addEventListener(type, event => {
            if (drag?.id === event.pointerId) reset()
        })
    }
    window.addEventListener('blur', reset)
    window.addEventListener('pageshow', () => {
        reset()
        handle.disabled = false
        form.elements.confirmation.value = ''
    })
    handle.addEventListener('click', event => {
        if (event.detail === 0 && !drag &&
            window.confirm('Permanently delete all workouts and meals and reset preferences? This cannot be undone.')) {
            submit()
        }
    })
})()
