let displayedMonth = new Date()
displayedMonth = new Date(displayedMonth.getFullYear(), displayedMonth.getMonth(), 1)
let selectedDate = new Date()
let monthActivity = new Map()
let monthSessions = []

const requestedDate = new URLSearchParams(window.location.search).get('date')
if (requestedDate && /^\d{4}-\d{2}-\d{2}$/.test(requestedDate)) {
    const parsedDate = new Date(`${requestedDate}T00:00:00`)
    if (!Number.isNaN(parsedDate.getTime())) {
        selectedDate = parsedDate
        displayedMonth = new Date(parsedDate.getFullYear(), parsedDate.getMonth(), 1)
    }
}

function toDateKey(date) {
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
}

function showMessage(list, message) {
    const item = document.createElement('li')
    item.className = 'empty'
    item.textContent = message
    list.appendChild(item)
}

async function loadCalendarMonth() {
    const monthKey = `${displayedMonth.getFullYear()}-${String(displayedMonth.getMonth() + 1).padStart(2, '0')}`
    const now = new Date()
    const isCurrentMonth =
        displayedMonth.getFullYear() === now.getFullYear() &&
        displayedMonth.getMonth() === now.getMonth()
    document.getElementById('calendar-today').classList.toggle('hidden', isCurrentMonth)
    document.getElementById('month-label').textContent = displayedMonth.toLocaleDateString('en-US', {
        month: 'long',
        year: 'numeric'
    })

    const [activityResponse, sessionsResponse] = await Promise.all([
        fetch(`/api/calendar?month=${monthKey}`),
        fetch('/api/sessions')
    ])

    if (!activityResponse.ok || !sessionsResponse.ok) {
        document.getElementById('calendar-days').textContent = 'Could not load calendar activity.'
        return
    }

    const activityData = await activityResponse.json()
    monthSessions = await sessionsResponse.json()
    monthActivity = new Map(activityData.days.map(day => [day.date, day]))
    renderCalendarDays()
    await loadSelectedDay()
}

function renderCalendarDays() {
    const grid = document.getElementById('calendar-days')
    grid.replaceChildren()

    const year = displayedMonth.getFullYear()
    const month = displayedMonth.getMonth()
    const startWeekday = new Date(year, month, 1).getDay()
    const numberOfDays = new Date(year, month + 1, 0).getDate()

    for (let blank = 0; blank < startWeekday; blank += 1) {
        const spacer = document.createElement('span')
        spacer.className = 'calendar-spacer'
        grid.appendChild(spacer)
    }

    for (let dayNumber = 1; dayNumber <= numberOfDays; dayNumber += 1) {
        const day = new Date(year, month, dayNumber)
        const key = toDateKey(day)
        const activity = monthActivity.get(key)
        const button = document.createElement('button')
        button.type = 'button'
        button.className = 'calendar-day'
        if (toDateKey(selectedDate) === key) button.classList.add('selected')
        if (toDateKey(new Date()) === key) button.classList.add('today')
        button.setAttribute('aria-label', `${day.toLocaleDateString('en-US', {month: 'long', day: 'numeric'})}${activity ? `, ${activity.session_count} workouts, ${activity.food_count} food logs` : ''}`)

        const number = document.createElement('span')
        number.className = 'calendar-day-number'
        number.textContent = dayNumber
        button.appendChild(number)

        if (activity) {
            const markers = document.createElement('span')
            markers.className = 'calendar-markers'
            if (activity.session_count > 0) {
                const marker = document.createElement('i')
                marker.className = 'legend-dot workout-dot'
                marker.setAttribute('aria-label', 'Workout')
                markers.appendChild(marker)
            }
            if (activity.food_count > 0) {
                const marker = document.createElement('i')
                marker.className = 'legend-dot food-dot'
                marker.setAttribute('aria-label', 'Food log')
                markers.appendChild(marker)
            }
            button.appendChild(markers)
        } else {
            const markerSpace = document.createElement('span')
            markerSpace.className = 'calendar-markers'
            button.appendChild(markerSpace)
        }

        button.addEventListener('click', async () => {
            selectedDate = day
            renderCalendarDays()
            await loadSelectedDay()
        })
        grid.appendChild(button)
    }
}

async function loadSelectedDay() {
    const dateKey = toDateKey(selectedDate)
    document.getElementById('selected-day-meal-link').href = `/meal?date=${dateKey}`
    document.getElementById('selected-date-label').textContent = selectedDate.toLocaleDateString('en-US', {
        weekday: 'long',
        month: 'long',
        day: 'numeric',
        year: 'numeric'
    })

    const sessionsList = document.getElementById('calendar-sessions')
    const foodsList = document.getElementById('calendar-foods')
    sessionsList.replaceChildren()
    foodsList.replaceChildren()

    const sessionsForDay = monthSessions.filter(session => session.date.slice(0, 10) === dateKey)
    if (sessionsForDay.length === 0) {
        showMessage(sessionsList, 'No workouts logged on this day.')
    }

    for (const session of sessionsForDay) {
        const item = document.createElement('li')
        item.className = 'summary-row'
        item.textContent = new Date(session.date).toLocaleTimeString('en-US', {
            hour: 'numeric',
            minute: '2-digit'
        }) + ` · ${session.exercise_count} exercises`
        sessionsList.appendChild(item)
    }

    const foodResponse = await fetch(`/api/food-logs?date=${dateKey}`)
    if (!foodResponse.ok) {
        document.getElementById('calendar-food-summary').textContent = 'Could not load food logs.'
        return
    }

    const foods = await foodResponse.json()
    let calories = 0
    for (const food of foods) {
        calories += food.calories * food.servings
        const item = document.createElement('li')
        item.className = 'summary-row'
        item.textContent = `${food.food_name} · ${food.servings} serving${food.servings === 1 ? '' : 's'}`
        foodsList.appendChild(item)
    }
    document.getElementById('calendar-food-summary').textContent = `${Math.round(calories)} calories logged`
    if (foods.length === 0) showMessage(foodsList, 'No food logged on this day.')
}

document.getElementById('month-prev').addEventListener('click', async () => {
    displayedMonth = new Date(displayedMonth.getFullYear(), displayedMonth.getMonth() - 1, 1)
    selectedDate = new Date(displayedMonth.getFullYear(), displayedMonth.getMonth(), 1)
    await loadCalendarMonth()
})

document.getElementById('month-next').addEventListener('click', async () => {
    displayedMonth = new Date(displayedMonth.getFullYear(), displayedMonth.getMonth() + 1, 1)
    selectedDate = new Date(displayedMonth.getFullYear(), displayedMonth.getMonth(), 1)
    await loadCalendarMonth()
})

async function moveCalendarYear(yearOffset) {
    const newYear = displayedMonth.getFullYear() + yearOffset
    const month = displayedMonth.getMonth()
    const lastDay = new Date(newYear, month + 1, 0).getDate()
    displayedMonth = new Date(newYear, month, 1)
    selectedDate = new Date(newYear, month, Math.min(selectedDate.getDate(), lastDay))
    await loadCalendarMonth()
}

document.getElementById('year-prev').addEventListener('click', () => moveCalendarYear(-1))
document.getElementById('year-next').addEventListener('click', () => moveCalendarYear(1))

document.getElementById('calendar-today').addEventListener('click', async () => {
    selectedDate = new Date()
    displayedMonth = new Date(selectedDate.getFullYear(), selectedDate.getMonth(), 1)
    await loadCalendarMonth()
})

loadCalendarMonth()
