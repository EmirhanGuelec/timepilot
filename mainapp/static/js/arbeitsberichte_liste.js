(function(){
            const isAdmin = {{ is_admin|yesno:"true,false" }};

            // Upload handling: forward selected file into hidden form and submit
            const uploadInput = document.getElementById('upload-json-input');
            const uploadFileInput = document.getElementById('upload-json-file');
            const uploadForm = document.getElementById('upload-json-form');
            const uploadTargetEmail = document.getElementById('upload-target-email');

            uploadInput && uploadInput.addEventListener('change', function(ev){
                const f = ev.target.files[0];
                if (!f) return;
                if (!f.name.endsWith('.json')) { alert('Bitte nur .json Dateien hochladen.'); return; }
                // put file into visible file input inside the form
                uploadFileInput.files = ev.target.files;
                // if admin, ask which user to import into
                if (isAdmin) {
                    const email = prompt('Email des Zielbenutzers (leer = Ihr eigenes Konto):');
                    if (email) uploadTargetEmail.value = email;
                }
                uploadForm.submit();
            });

            // Download handling
            const downloadBtn = document.getElementById('download-json-btn');
            const adminModal = document.getElementById('admin-download-modal');
            const adminCancel = document.getElementById('admin-download-cancel');
            const adminConfirm = document.getElementById('admin-download-confirm');
            const adminSelect = document.getElementById('admin-user-select');

            downloadBtn && downloadBtn.addEventListener('click', function(){
                if (isAdmin) {
                    // show modal
                    adminModal.style.display = 'flex';
                } else {
                    // non-admin: direct download (current user's data)
                    window.location.href = '{% url "export_user_data" %}';
                }
            });

            adminCancel && adminCancel.addEventListener('click', function(ev){ ev.preventDefault(); adminModal.style.display = 'none'; });

            adminConfirm && adminConfirm.addEventListener('click', function(ev){
                ev.preventDefault();
                const email = adminSelect ? adminSelect.value : '';
                if (!email) { alert('Bitte einen Benutzer auswählen.'); return; }
                // navigate to export endpoint with email param
                const url = new URL('{% url "export_user_data" %}', window.location.origin);
                url.searchParams.set('email', email);
                window.location.href = url.toString();
            });
        })();