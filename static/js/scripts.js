document.addEventListener('DOMContentLoaded', function() {
    const toggleTruthBtns = document.querySelectorAll('.toggle-truth-btn');
    const updateIsOnlineBtns = document.querySelectorAll('.update-is-online-btn');
    const updateLastOnlineBtns = document.querySelectorAll('.update-last-online-btn');
    const updateCustomLastOnlineBtns = document.querySelectorAll('.update-custom-last-online-btn');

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
});
