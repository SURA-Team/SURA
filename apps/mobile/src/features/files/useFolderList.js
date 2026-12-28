import { useCallback, useRef, useState } from "react";
import { FOLDER_PAGE_SIZE } from "@/features/files/folder-model";
import { listFolders } from "@/services/files/folders-service";

/**
 * Pastas de um nível (`listFolders`): a raiz, sem `parentId`, ou as subpastas de
 * uma pasta. `reload` recarrega a primeira página; `loadMore` junta a seguinte.
 * `canCreateFolder` vem do servidor (M1 do plano): o aplicativo não repete a regra
 * de quem é responsável da unidade (FR-001; princípio VIII).
 */
export default function useFolderList({ parentId, search, context }) {
  const [folders, setFolders] = useState([]);
  const [totalItems, setTotalItems] = useState(0);
  const [pages, setPages] = useState({ loaded: 0, total: 0 });
  const [state, setState] = useState("loading");
  const [error, setError] = useState(null);
  const [canCreateFolder, setCanCreateFolder] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const requestRef = useRef(0);

  const reload = useCallback(() => {
    const requestId = ++requestRef.current;
    setState("loading");
    listFolders({ parentId, search, page: 1, pageSize: FOLDER_PAGE_SIZE }, context)
      .then((response) => {
        if (requestId !== requestRef.current) return;
        setFolders(response.items);
        setTotalItems(response.pagination.totalItems);
        setPages({ loaded: 1, total: response.pagination.totalPages });
        setCanCreateFolder(Boolean(response.canCreateFolder));
        setError(null);
        setState("ready");
      })
      .catch((failure) => {
        if (requestId !== requestRef.current) return;
        setError(failure);
        setState("error");
      });
  }, [context, parentId, search]);

  const loadMore = useCallback(() => {
    const requestId = requestRef.current;
    const nextPage = pages.loaded + 1;
    setLoadingMore(true);
    listFolders({ parentId, search, page: nextPage, pageSize: FOLDER_PAGE_SIZE }, context)
      .then((response) => {
        if (requestId !== requestRef.current) return;
        setFolders((current) => {
          const known = new Set(current.map((folder) => folder.id));
          return [...current, ...response.items.filter((folder) => !known.has(folder.id))];
        });
        setTotalItems(response.pagination.totalItems);
        setPages({ loaded: nextPage, total: response.pagination.totalPages });
      })
      .catch(() => {})
      .finally(() => {
        if (requestId === requestRef.current) setLoadingMore(false);
      });
  }, [context, pages.loaded, parentId, search]);

  return {
    folders,
    totalItems,
    state,
    error,
    canCreateFolder,
    hasMore: pages.loaded < pages.total,
    loadingMore,
    reload,
    loadMore,
  };
}
