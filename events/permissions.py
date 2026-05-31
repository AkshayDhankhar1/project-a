from rest_framework import permissions


class IsSeeker(permissions.BasePermission):
    """Allow access only to seekers"""
    message = "Only seekers can perform this action"
    
    def has_permission(self, request, view):
        return (request.user and 
                request.user.is_authenticated and 
                hasattr(request.user, 'user_role') and 
                request.user.user_role.role == 'seeker')


class IsFacilitator(permissions.BasePermission):
    """Allow access only to facilitators"""
    message = "Only facilitators can perform this action"
    
    def has_permission(self, request, view):
        return (request.user and 
                request.user.is_authenticated and 
                hasattr(request.user, 'user_role') and 
                request.user.user_role.role == 'facilitator')


class IsEventCreator(permissions.BasePermission):
    """Allow access only to event creator"""
    message = "Only event creator can perform this action"
    
    def has_object_permission(self, request, view, obj):
        return obj.created_by == request.user


class IsEnrollmentOwner(permissions.BasePermission):
    """Allow access only to enrollment owner"""
    message = "Only enrollment owner can perform this action"
    
    def has_object_permission(self, request, view, obj):
        return obj.seeker == request.user
