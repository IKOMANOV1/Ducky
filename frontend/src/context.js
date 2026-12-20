import { createContext, useContext } from 'react'

// Stan współdzielony przez strony: zalogowany użytkownik, dane rynku, lista obserwowanych.
export const AppContext = createContext(null)
export const useApp = () => useContext(AppContext)

export const can = (user, permission) => !!user?.permissions?.includes(permission)
