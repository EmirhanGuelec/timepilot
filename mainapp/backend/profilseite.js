(function(){
        let currentUserId = {{ user_id | default:1 }};
        
        function togglePasswordEdit() {
            const row = document.getElementById("passwort-row");
            const valueSpan = document.getElementById("passwort-value");
            const btn = row.querySelector("button");

            if (!row.querySelector(".password-inputs")) {
                valueSpan.innerHTML = `
                    <div class="password-inputs">
                        <input type="password" id="new-password" placeholder="Neues Passwort" />
                        <input type="password" id="confirm-password" placeholder="Passwort bestätigen" />
                    </div>`;
                btn.textContent = "Speichern";
                btn.onclick = savePassword;
            }
        }

        function savePassword() {
            const newPassword = document.getElementById("new-password").value.trim();
            const confirmPassword = document.getElementById("confirm-password").value.trim();

            if (!newPassword || !confirmPassword) {
                alert("Beide Passwortfelder sind erforderlich.");
                return;
            }

            if (newPassword !== confirmPassword) {
                alert("Passwörter stimmen nicht überein.");
                return;
            }

            // Submit via hidden form to use Django CSRF token
            document.getElementById("new_password_input").value = newPassword;
            document.getElementById("confirm_password_input").value = confirmPassword;
            document.getElementById("password-change-form").submit();
        }

        function toggleRoleEdit() {
            const row = document.getElementById("rolle-row");
            const valueSpan = document.getElementById("rolle-value");
            const btn = row.querySelector("button");
            
            if (!row.querySelector("select")) {
                const currentRole = "{{ role }}";
                let roleOptions = '';
                
                if (currentRole === "Einfacher Nutzer") {
                    roleOptions = '<option value="VIP Anwender">VIP Anwender</option>';
                } else if (currentRole === "VIP Anwender") {
                    roleOptions = '<option value="Administrator">Administrator</option>';
                } else {
                    alert("Sie sind bereits Administrator und können keine weitere Rolle beantragen.");
                    return;
                }
                
                valueSpan.innerHTML = `
                    <div style="display: flex; flex-direction: column; gap: 10px;">
                        <select id="rolle-select" style="padding: 8px; border-radius: 4px; border: 1px solid #ddd;">
                            ${roleOptions}
                        </select>
                        <textarea id="rolle-reason" placeholder="Begründung für die Rollenanfrage..." 
                                  style="padding: 10px; border-radius: 4px; border: 1px solid #ddd; min-height: 100px; 
                                         resize: vertical; font-family: Arial, sans-serif; font-size: 14px; line-height: 1.5;
                                         width: 100%; box-sizing: border-box; overflow-y: auto;" 
                                  oninput="this.style.height = 'auto'; this.style.height = (this.scrollHeight) + 'px';"></textarea>
                    </div>`;
                btn.textContent = "Speichern";
                
                // Initialize auto-resize
                setTimeout(() => {
                    const textarea = document.getElementById("rolle-reason");
                    if (textarea) {
                        textarea.style.height = 'auto';
                        textarea.style.height = (textarea.scrollHeight) + 'px';
                    }
                }, 0);
            } else {
                const selectedRole = document.getElementById("rolle-select").value;
                const reason = document.getElementById("rolle-reason").value.trim();
                
                if (!reason) {
                    alert("Bitte geben Sie eine Begründung für Ihre Rollenanfrage ein.");
                    return;
                }
                
                // submit via hidden form
                document.getElementById('requested_role_input').value = selectedRole;
                document.getElementById('role_reason_input').value = reason;
                document.getElementById('role-request-form').submit();
            }
        }

        function getCookie(name) {
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                        break;
                    }
                }
            }
            return cookieValue;
        }
    })();