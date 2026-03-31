def save_profile_picture(backend, user, response, *args, **kwargs):
    if backend.name == 'facebook':
        if response.get('picture'):
            picture_url = response['picture']['data']['url']
            # Save profile picture logic here
    
    elif backend.name == 'google-oauth2':
        if response.get('picture'):
            picture_url = response['picture']
            # Save profile picture logic here
    
    elif backend.name == 'twitter':
        if response.get('profile_image_url'):
            picture_url = response['profile_image_url']
            # Save profile picture logic here
    
    elif backend.name == 'linkedin-oauth2':
        if response.get('profilePicture'):
            # LinkedIn has a complex structure for profile pictures
            picture_elements = response['profilePicture']['displayImage~']['elements']
            if picture_elements:
                picture_url = picture_elements[-1]['identifiers'][0]['identifier']
                # Save profile picture logic here