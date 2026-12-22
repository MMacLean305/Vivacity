function localDateString(date) {
    const year = date.getFullYear()
    const month = String(date.getMonth() + 1).padStart(2, '0')
    const day = String(date.getDate()).padStart(2, '0')
    return `${year}-${month}-${day}`
}

function showListMessage(list, message) {
    const item = document.createElement('li')
    item.className = 'empty'
    item.textContent = message
    list.appendChild(item)
}

async function loadHomeSummary() {
    const now = new Date()
    document.getElementById('today-date').textContent = now.toLocaleDateString('en-US', {
        weekday: 'long',
        month: 'long',
        day: 'numeric'
    })

    const [sessionsResponse, foodResponse] = await Promise.all([
        fetch('/api/sessions'),
        fetch(`/api/food-logs?date=${localDateString(now)}`)
    ])

    const sessionList = document.getElementById('session-list')
    const foodList = document.getElementById('food-list')
    const todayKey = localDateString(now)

    if (sessionsResponse.ok) {
        const allSessions = await sessionsResponse.json()
        const sessions = allSessions.filter(session => session.date.slice(0, 10) === todayKey)
        document.getElementById('session-count').textContent =
            `${sessions.length} session${sessions.length === 1 ? '' : 's'} today`
        for (const session of sessions) {
            const item = document.createElement('li')
            item.className = 'summary-row'
            const date = new Date(session.date).toLocaleString('en-US', {
                month: 'short',
                day: 'numeric',
                hour: 'numeric',
                minute: '2-digit'
            })
            item.textContent = `${date} · ${session.exercise_count} exercises`
            sessionList.appendChild(item)
        }
        if (sessions.length === 0) showListMessage(sessionList, 'No sessions today. Start one when you are ready.')
    } else {
        showListMessage(sessionList, 'Could not load sessions.')
    }

    if (foodResponse.ok) {
        const foods = await foodResponse.json()
        let calories = 0
        let protein = 0
        let carbs = 0
        let fat = 0

        for (const food of foods) {
            calories += food.calories * food.servings
            protein += food.protein * food.servings
            carbs += food.carbs * food.servings
            fat += food.fat * food.servings
            const item = document.createElement('li')
            item.className = 'summary-row'
            item.textContent = `${food.food_name} · ${food.servings} serving${food.servings === 1 ? '' : 's'}`
            foodList.appendChild(item)
        }

        document.getElementById('food-total-calories').textContent = `${Math.round(calories)} cal`
        document.getElementById('food-macros').textContent =
            `Protein ${Math.round(protein)}g · Carbs ${Math.round(carbs)}g · Fat ${Math.round(fat)}g`
        if (foods.length === 0) showListMessage(foodList, 'No food logged today.')
    } else {
        showListMessage(foodList, "Could not load today's food log.")
    }
}

loadHomeSummary()
