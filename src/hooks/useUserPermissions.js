import { useEffect, useState } from "react";
import { getUserPermissions } from "../services/permissions/permissions-service";

export default function useUserPermissions() {
  const [permissions, setPermissions] = useState([]);

  useEffect(() => {
    let isMounted = true;

    getUserPermissions()
      .then((nextPermissions) => {
        if (isMounted) setPermissions(nextPermissions);
      })
      .catch(() => {
        if (isMounted) setPermissions([]);
      });

    return () => {
      isMounted = false;
    };
  }, []);

  return permissions;
}
