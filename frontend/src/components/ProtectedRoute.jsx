import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

function ProtectedRoute({ children, waitForSync = true }) {
  const { token, loading } = useAuth()

  if (!token) {
    return <Navigate to="/login" replace />
  }

  if (loading && waitForSync) return <div className="app-launch" role="status">Commune</div>

  return children
}

export default ProtectedRoute
