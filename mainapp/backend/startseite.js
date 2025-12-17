(function(){
        let currentDate = new Date();

        function formatMonth(date) {
            const months = ['Januar', 'Februar', 'März', 'April', 'Mai', 'Juni', 
                          'Juli', 'August', 'September', 'Oktober', 'November', 'Dezember'];
            return months[date.getMonth()];
        }

        function previousMonth() {
            currentDate.setMonth(currentDate.getMonth() - 1);
            renderCalendar();
        }

        function nextMonth() {
            currentDate.setMonth(currentDate.getMonth() + 1);
            renderCalendar();
        }
        
        function renderCalendar() {
            const year = currentDate.getFullYear();
            const month = currentDate.getMonth();
            
            // Update header
            document.getElementById('month-year-header').textContent = 
                `${formatMonth(currentDate)} ${year}`;
            
            // Erster Tag des Monats
            const firstDay = new Date(year, month, 1);
            const lastDay = new Date(year, month + 1, 0);
            
            // Wochentag des ersten Tags (0 = Sonntag, anpassen auf Montag = 0)
            let startDay = firstDay.getDay() - 1;
            if (startDay === -1) startDay = 6;
            
            // Tage des vorherigen Monats
            const prevMonthDays = new Date(year, month, 0).getDate();
            
            const grid = document.getElementById('calendar-grid');
            
            // Lösche alte Zellen (behalte Header)
            const oldCells = grid.querySelectorAll('.calendar-cell');
            oldCells.forEach(cell => cell.remove());
            
            const today = new Date();
            today.setHours(0, 0, 0, 0);
            
            // Vorheriger Monat
            for (let i = startDay - 1; i >= 0; i--) {
                const day = prevMonthDays - i;
                const cell = createDayCell(day, true, year, month - 1);
                grid.appendChild(cell);
            }
            
            // Aktueller Monat
            for (let day = 1; day <= lastDay.getDate(); day++) {
                const cellDate = new Date(year, month, day);
                cellDate.setHours(0, 0, 0, 0);
                const isToday = cellDate.getTime() === today.getTime();
                const cell = createDayCell(day, false, year, month, isToday);
                grid.appendChild(cell);
            }
            
            // Nächster Monat (auffüllen auf vollständige Wochen)
            const totalCells = grid.querySelectorAll('.calendar-cell').length;
            const remainingCells = 42 - totalCells; // 6 Wochen
            for (let day = 1; day <= remainingCells; day++) {
                const cell = createDayCell(day, true, year, month + 1);
                grid.appendChild(cell);
            }
            
            // Berichte laden
            loadBerichteForMonth();
        }
        
        function createDayCell(day, isOtherMonth, year, month, isToday = false) {
            const cell = document.createElement('div');
            cell.className = 'calendar-cell';
            if (isOtherMonth) cell.classList.add('other-month');
            if (isToday) cell.classList.add('today');
            
            cell.dataset.date = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
            
            const dayNumber = document.createElement('div');
            dayNumber.className = 'day-number';
            dayNumber.textContent = day;
            cell.appendChild(dayNumber);
            
            return cell;
        }
        
        function loadBerichteForMonth() {
            {% if berichte_json %}
            const berichte = {{ berichte_json|safe }};
            
            berichte.forEach(bericht => {
                const cell = document.querySelector(`[data-date="${bericht.datum}"]`);
                if (cell && !cell.classList.contains('other-month')) {
                    const marker = document.createElement('div');
                    marker.className = 'bericht-marker';
                    marker.textContent = `${bericht.modul} (${Math.floor(bericht.minuten/60)}h ${bericht.minuten%60}m)`;
                    marker.title = bericht.bericht;
                    marker.onclick = (e) => {
                        e.stopPropagation();
                        alert(`Modul: ${bericht.modul}\nDauer: ${Math.floor(bericht.minuten/60)}h ${bericht.minuten%60}m\nBericht: ${bericht.bericht}`);
                    };
                    cell.appendChild(marker);
                }
            });
            {% endif %}
        }
        
        document.addEventListener('DOMContentLoaded', function() {
            renderCalendar();
        });
    })();