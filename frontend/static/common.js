window.Vivacity = {
    csrfHeaders(includeJson = false) {
        const headers = {
            'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content
        }
        if (includeJson) headers['Content-Type'] = 'application/json'
        return headers
    },

    localDateString(date = new Date()) {
        const year = date.getFullYear()
        const month = String(date.getMonth() + 1).padStart(2, '0')
        const day = String(date.getDate()).padStart(2, '0')
        return `${year}-${month}-${day}`
    },

    showEmptyMessage(list, message) {
        const item = document.createElement('li')
        item.className = 'empty'
        item.textContent = message
        list.appendChild(item)
    }
}
