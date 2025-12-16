"""Stubs for role helpers (role-change logic disabled).

The full role-change implementation was removed per request. These
stubs keep the public functions used by `mainapp.views` so imports
remain valid. Reimplement the logic later as needed.
"""
from typing import Dict, Any, List
from mainapp.models import User


def get_role_requests() -> List[Dict[str, Any]]:
	"""Return empty list: role requests are currently not managed here.

	Keep stub for compatibility; real implementation may use a separate model.
	"""
	return []


def save_role_requests(requests: List[Dict[str, Any]]):
	"""No-op placeholder."""
	return None


def save_role_lists():
	"""No-op placeholder."""
	return None


def is_user_permitted(user_id: int, required_role: str) -> bool:
	"""Check whether the given user id has at least the required role.

	Roles in the DB use human-readable names (e.g. 'Administrator', 'VIP Anwender',
	'Einfacher Nutzer'). This function maps common required_role strings
	('user', 'vip', 'admin') to those names and returns True when the user's
	assigned role meets or exceeds the required privilege.
	"""
	if not user_id:
		return False

	try:
		user = User.objects.get(id=int(user_id))
	except Exception:
		return False

	req = (required_role or 'user').lower()
	role_name = (user.role.name if user.role else '').lower()

	# Everyone authenticated is a 'user'
	if req in ('user', 'benutzer', 'einfacher Nutzer'.lower()):
		return True

	# VIP: allow VIP users and administrators
	if req in ('vip', 'vip anwender', 'vipanwender'):
		return ('vip' in role_name) or ('administrator' in role_name) or ('admin' in role_name)

	# Admin: require administrator
	if req in ('admin', 'administrator'):
		return ('administrator' in role_name) or ('admin' in role_name)

	# Fallback: be conservative
	return False


def request_role_change(user_id: int, requested_role: str) -> Dict[str, Any]:
	return {'success': False, 'message': 'role-change disabled'}


def approve_role_request(request_id: int) -> Dict[str, Any]:
	return {'success': False, 'message': 'role-change disabled'}


def reject_role_request(request_id: int) -> Dict[str, Any]:
	return {'success': False, 'message': 'role-change disabled'}



