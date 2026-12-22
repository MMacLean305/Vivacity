let selectedFood = null
let foodSearchTimer = null

function csrfHeaders() {
    return {
        'Content-Type': 'application/json',
        'X-CSRFToken': window.csrfToken
    }
}

function localToday() {
    const today = new Date()
    const month = String(today.getMonth() + 1).padStart(2, '0')
    const day = String(today.getDate()).padStart(2, '0')
    return `${today.getFullYear()}-${month}-${day}`
}

function showEmptyMessage(list, message) {
    const item = document.createElement('li')
    item.className = 'empty'
    item.textContent = message
    list.appendChild(item)
}

const foodDate = document.getElementById('food-date')
foodDate.value = new URLSearchParams(window.location.search).get('date') || localToday()

document.getElementById('food-search').addEventListener('input', event => {
    selectedFood = null
    clearTimeout(foodSearchTimer)
    const query = event.target.value.trim()
    const results = document.getElementById('food-results')
    results.replaceChildren()
    if (!query) return

    foodSearchTimer = setTimeout(async () => {
        const response = await fetch(`/api/foods?search=${encodeURIComponent(query)}`)
        if (!response.ok) {
            showEmptyMessage(results, 'Food search failed.')
            return
        }

        const foods = await response.json()
        if (event.target.value.trim() !== query) return
        if (foods.length === 0) {
            showEmptyMessage(results, 'No foods found.')
            return
        }

        for (const food of foods) {
            const item = document.createElement('li')
            item.className = 'result-row'
            item.textContent = `${food.name} · ${Math.round(food.calories)} cal / 100g`
            item.addEventListener('click', () => {
                selectedFood = food
                for (const result of results.children) result.classList.remove('selected')
                item.classList.add('selected')
            })
            results.appendChild(item)
        }
    }, 300)
})

document.getElementById('food-save').addEventListener('click', async () => {
    const error = document.getElementById('food-error')
    error.textContent = ''
    if (!selectedFood) {
        error.textContent = 'Choose a food from the search results.'
        return
    }

    const date = foodDate.value
    const response = await fetch('/api/food-logs', {
        method: 'POST',
        headers: csrfHeaders(),
        body: JSON.stringify({
            fdc_id: selectedFood.fdc_id,
            servings: Number(document.getElementById('food-servings').value),
            date: date
        })
    })
    if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        error.textContent = data.error || 'Could not add this food.'
        return
    }

    window.location.href = `/calendar?date=${encodeURIComponent(date)}`
})
