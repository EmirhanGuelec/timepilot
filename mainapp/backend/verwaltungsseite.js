(function(){
            // Load pending requests from backend and allow admin to approve/reject
            const adminId = {{ admin_id|default:1 }};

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

            function fetchRequests(){
                fetch(`/api/role-requests/?user_id=${adminId}`)
                    .then(r => r.json())
                    .then(data => {
                        if (!data.success) {
                            alert('Fehler: ' + (data.message || 'konnte Anträge nicht laden'));
                            return;
                        }
                        renderRequests(data.requests || []);
                    })
                    .catch(err => {
                        console.error('Fehler beim Laden der Anträge', err);
                        alert('Fehler beim Laden der Anträge');
                    });
            }

            function renderRequests(requests){
                const ul = document.getElementById('requestList');
                if(!ul) return;
                ul.innerHTML='';
                requests.forEach(r=>{
                    const li = document.createElement('li');
                    li.dataset.id = r.id;
                    const left = document.createElement('div');
                    left.style.flex='1';
                    left.innerHTML = '<strong>Rollenantrag: '+(r.requested_role||'')+'</strong><br/><small>von: '+(r.user_name||('ID '+r.user_id))+'</small>';
                    li.appendChild(left);
                    const actions = document.createElement('div');
                    const viewBtn = document.createElement('button');
                    viewBtn.className='btn small-btn';
                    viewBtn.textContent='Ansehen';
                    viewBtn.addEventListener('click', ()=>showRequest(r));
                    const acceptBtn = document.createElement('button');
                    acceptBtn.className='btn small-btn';
                    acceptBtn.style.marginLeft='6px';
                    acceptBtn.textContent='Annehmen';
                    acceptBtn.addEventListener('click', (e)=>{ e.stopPropagation(); approveRequest(r.id); });
                    const rejectBtn = document.createElement('button');
                    rejectBtn.className='btn secondary small-btn';
                    rejectBtn.style.marginLeft='6px';
                    rejectBtn.textContent='Ablehnen';
                    rejectBtn.addEventListener('click', (e)=>{ e.stopPropagation(); rejectRequest(r.id); });
                    actions.appendChild(viewBtn);
                    actions.appendChild(acceptBtn);
                    actions.appendChild(rejectBtn);
                    li.appendChild(actions);
                    ul.appendChild(li);
                });
            }

            let currentRequest = null;
            function showRequest(r){
                currentRequest = r;
                document.getElementById('modalTitle').textContent = 'Antrag von: ' + (r.user_name || ('ID ' + r.user_id));
                document.getElementById('modalBody').innerHTML = '<strong>Gewünschte Rolle:</strong> ' + (r.requested_role || '') + '<br/><br/>' +
                    '<strong>Status:</strong> ' + (r.status || '') + '<br/>' + (r.reason ? ('<br/><strong>Begründung:</strong><br/>' + r.reason) : '');
                document.getElementById('requestModal').style.display='block';
                document.getElementById('requestModal').setAttribute('aria-hidden','false');
            }

            function approveRequest(id){
                if(!confirm('Diesen Antrag annehmen?')) return;
                const payload = { admin_id: adminId, request_id: id };
                fetch('/api/approve-role/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify(payload)
                })
                .then(r => r.json())
                .then(data => {
                    if (!data.success) {
                        alert('Fehler: ' + (data.message || 'approve failed'));
                        return;
                    }
                    fetchRequests();
                    alert('Antrag genehmigt.');
                })
                .catch(err => { console.error(err); alert('Fehler beim Genehmigen'); });
            }

            function rejectRequest(id){
                if(!confirm('Diesen Antrag ablehnen?')) return;
                const payload = { admin_id: adminId, request_id: id };
                fetch('/api/reject-role/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCookie('csrftoken')
                    },
                    body: JSON.stringify(payload)
                })
                .then(r => r.json())
                .then(data => {
                    if (!data.success) {
                        alert('Fehler: ' + (data.message || 'reject failed'));
                        return;
                    }
                    fetchRequests();
                    alert('Antrag abgelehnt.');
                })
                .catch(err => { console.error(err); alert('Fehler beim Ablehnen'); });
            }

            function closeModal(){
                const modal = document.getElementById('requestModal');
                if(modal) modal.style.display='none';
                if(modal) modal.setAttribute('aria-hidden','true');
                currentRequest=null;
            }

            document.addEventListener('DOMContentLoaded', function(){
                const close = document.getElementById('modalClose'); if(close) close.addEventListener('click', closeModal);
                const acc = document.getElementById('modalAccept'); if(acc) acc.addEventListener('click', ()=>{ if(currentRequest) approveRequest(currentRequest.id); });
                const rej = document.getElementById('modalReject'); if(rej) rej.addEventListener('click', ()=>{ if(currentRequest) rejectRequest(currentRequest.id); });
                fetchRequests();
            });
        })();