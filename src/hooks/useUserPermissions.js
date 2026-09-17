import { useEffect, useState } from "react";
import useAuth from "./useAuth";
import { getUserPermissions } from "../services/permissions/permissions-service";

export default function useUserPermissions() {
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState([]);

  useEffect(() => {
    let isMounted = true;

    getUserPermissions({ roles })
      .then((nextPermissions) => {
        if (isMounted) setPermissions(nextPermissions);
      })
      .catch(() => {
        if (isMounted) setPermissions([]);
      });

    return () => {
      isMounted = false;
    };
  }, [roles]);

  return permissions;
}
