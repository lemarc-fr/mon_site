document.addEventListener('DOMContentLoaded', function() {
    const toggleTruthBtns = document.querySelectorAll('.toggle-truth-btn');
    const updateIsOnlineBtns = document.querySelectorAll('.update-is-online-btn');
    const updateLastOnlineBtns = document.querySelectorAll('.update-last-online-btn');
    const updateCustomLastOnlineBtns = document.querySelectorAll('.update-custom-last-online-btn');
    const actualiseBtn = document.getElementById('actualise-btn');

    toggleTruthBtns.forEach(button => {
        button.addEventListener('click', function() {
            const computerName = this.getAttribute('data-computer-name');
            const truth = !JSON.parse(this.parentElement.previousElementSibling.textContent.toLowerCase());
            fetch('/update_truth', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ computer_name: computerName, truth: truth })
            })
            .then(response => response.json())
            .then(data => {
                if (data.msg === 'Truth updated') {
                    alert('Truth updated');
                    window.location.reload();
                }
            });
        });
    });

    updateIsOnlineBtns.forEach(button => {
        button.addEventListener('click', function() {
            const computerName = this.getAttribute('data-computer-name');
            const isOnline = !JSON.parse(this.parentElement.previousElementSibling.previousElementSibling.textContent.toLowerCase());
            fetch('/update_is_online', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ computer_name: computerName, is_online: isOnline })
            })
            .then(response => response.json())
            .then(data => {
                if (data.msg === 'Is Online updated') {
                    alert('Is Online updated');
                    window.location.reload();
                }
            });
        });
    });

    updateLastOnlineBtns.forEach(button => {
        button.addEventListener('click', function() {
            const computerName = this.getAttribute('data-computer-name');
            fetch('/update_last_online', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ computer_name: computerName })
            })
            .then(response => response.json())
            .then(data => {
                if (data.msg === 'Last Online updated') {
                    alert('Last Online updated');
                    window.location.reload();
                }
            });
        });
    });

    updateCustomLastOnlineBtns.forEach(button => {
        button.addEventListener('click', function() {
            const computerName = this.getAttribute('data-computer-name');
            const customLastOnline = document.getElementById(`custom-last-online-${computerName}`).value;
            fetch('/update_custom_last_online', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ computer_name: computerName, last_online: customLastOnline })
            })
            .then(response => response.json())
            .then(data => {
                if (data.msg === 'Custom Last Online updated') {
                    alert('Custom Last Online updated');
                    window.location.reload();
                }
            });
        });
    });

    actualiseBtn.addEventListener('click', function() {
        fetch('/refresh_status', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => response.json())
        .then(data => {
            const tableBody = document.querySelector('tbody');
            tableBody.innerHTML = '';
            data.forEach(computer => {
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
                        ` : ''}
                        <input type="text" id="custom-last-online-${computer.name}" placeholder="Enter custom last online">
                        <button class="update-custom-last-online-btn" data-computer-name="${computer.name}">Set Custom Last Online</button>
                    </td>
                `;
                tableBody.appendChild(row);
            });
        });
    });
});
