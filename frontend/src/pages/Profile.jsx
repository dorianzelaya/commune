import { useNavigate } from 'react-router-dom'
import { useLang } from '../i18n/LanguageContext'
import { useAuth } from '../context/AuthContext'
import ThemePicker from '../components/ThemePicker'
import LanguagePicker from '../components/LanguagePicker'

function Profile() {
  const { t } = useLang()
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const displayName = user?.first_name || user?.email || t('common.loading')
  const initial = user?.first_name?.[0]?.toUpperCase() || user?.email?.[0]?.toUpperCase() || '?'
  function handleLogout() {
    logout()
    navigate('/login')
  }
  return (
    <div className="page">
      <div className="page-header">
        <p className="readings-eyebrow">{t('profile.yourAccount')}</p>
        <h1 className="profile-title">{t('profile.title')}</h1>
      </div>
      <div className="page-content">
        <div className="profile-section">
          <div className="profile-account-card">
            <div className="profile-avatar">{initial}</div>
            <div className="profile-account-info">
              <p className="profile-name">{displayName}</p>
              {user?.email && <p className="profile-email">{user.email}</p>}
            </div>
          </div>
          <button className="profile-logout-btn" onClick={handleLogout}>{t('profile.logOut')}</button>
        </div>
        <ThemePicker />
        <LanguagePicker />
      </div>
    </div>
  )
}
export default Profile
