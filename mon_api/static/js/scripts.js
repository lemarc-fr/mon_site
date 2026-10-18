document.addEventListener('DOMContentLoaded', () => {
    const tableBody = document.querySelector('tbody');
    const actualiseBtn = document.getElementById('actualise-btn');

    function sendUpdate(computerName, field, value) {
        fetch('/update_field', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ computer_name: computerName, field: field, value: value })
        })
        .then(res => res.json())
        .then(data => {
            if (data.msg.includes('updated')) {
                alert(data.msg);
                refreshTable();
            }
        });
    }

    function buildRow(computer) {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${computer.name}</td>
            <td>${computer.is_online}</td>
            <td>${computer.last_online}</td>
            <td>${computer.last_update}</td>
            <td>${computer.truth}</td>
            <td>
                <button class="toggle-truth-btn" data-computer-name="${computer.name}">Toggle Truth</button>
                ${!computer.truth ? `
                    <button class="update-is-online-btn" data-computer-name="${computer.name}">Toggle Is Online</button>
                    <button class="update-last-online-btn" data-computer-name="${computer.name}">Update Last Online</button>
                    <input type="text" id="custom-last-online-${computer.name}" placeholder="Custom last online">
                    <button class="update-custom-last-online-btn" data-computer-name="${computer.name}">Set</button>
                    <button class="update-last-update-btn" data-computer-name="${computer.name}">Update Last Update</button>
                    <input type="text" id="custom-last-update-${computer.name}" placeholder="Custom last update">
                    <button class="update-custom-last-update-btn" data-computer-name="${computer.name}">Set</button>
                ` : ''}
            </td>
        `;
        return row;
    }

    function refreshTable() {
        fetch('/refresh_status')
            .then(res => res.json())
            .then(data => {
                tableBody.innerHTML = '';
                data.forEach(computer => tableBody.appendChild(buildRow(computer)));
            });
    }

    function getTime(){return new Date().toISOString().slice(0, 19).replace("T", " ")}

    tableBody.addEventListener('click', e => {
        const btn = e.target;
        const computerName = btn.getAttribute('data-computer-name');
        if (!computerName) return;

        const row = btn.closest('tr');
        const getFieldValue = (index) => row.children[index].textContent.toLowerCase() === 'true';

        if (btn.classList.contains('toggle-truth-btn')) {
            sendUpdate(computerName, 'truth', !getFieldValue(4));
        } else if (btn.classList.contains('update-is-online-btn')) {
            sendUpdate(computerName, 'is_online', !getFieldValue(1));
        } else if (btn.classList.contains('update-last-online-btn')) {
            sendUpdate(computerName, 'last_online', getTime());
        } else if (btn.classList.contains('update-custom-last-online-btn')) {
            const val = document.getElementById(`custom-last-online-${computerName}`).value;
            if (val) sendUpdate(computerName, 'last_online', val);
        } else if (btn.classList.contains('update-last-update-btn')) {
            sendUpdate(computerName, 'last_update', getTime());
        } else if (btn.classList.contains('update-custom-last-update-btn')) {
            const val = document.getElementById(`custom-last-update-${computerName}`).value;
            if (val) sendUpdate(computerName, 'last_update', val);
        }
    });

    actualiseBtn.addEventListener('click', refreshTable);
    refreshTable();
});
