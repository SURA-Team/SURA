import { useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import StateCard from "@/components/ui/StateCard";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import PermissionGroup from "@/features/links/components/PermissionGroup";
import SelectionActions from "@/features/links/components/SelectionActions";
import { forbiddenDialog, savedDialog } from "@/features/links/link-dialogs";
import {
  ADMIN_ROLE_NOTICE,
  UNRESTRICTED_SCOPE,
  groupPermissionsByModule,
  isSamePermissionSelection,
  rolePermissionsErrorMessage,
  toPermissionSelection,
  toRolePermissionsInput,
} from "@/features/links/link-messages";
import useLeaveGuard from "@/features/links/use-leave-guard";
import useAuth from "@/hooks/useAuth";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import {
  getRole,
  listPermissions,
  replaceRolePermissions,
} from "@/services/job-title-roles/job-title-roles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

/**
 * Vínculos → Perfis → permissões do perfil (VINC 06.2 e estados, 09.4 e 10.4;
 * seção 6.5 da Especificação de UX/UI — Vínculos; FEAT-USER-010 e ADR-007).
 *
 * As permissões do catálogo (`listPermissions`) aparecem agrupadas pelo módulo
 * que as declarou, com as do perfil (`getRole`) marcadas. "Salvar" envia a
 * lista completa (`replaceRolePermissions`), cada uma com o escopo, só entre os
 * que ela aceita. O `admin` aparece com o aviso, sem caixas e sem "Salvar".
 *
 * Uma permissão do perfil que saiu do catálogo (descontinuada) não aparece e
 * não é reenviada, porque o servidor a recusaria.
 */
export default function LinkRolePermissionsScreen() {
  const params = useLocalSearchParams();
  const code = Array.isArray(params.code) ? params.code[0] : params.code;
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const roles = user?.roles;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.ROLES_READ);
  const canEdit = permissions.includes(PERMISSIONS.ROLES_UPDATE);

  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [role, setRole] = useState(null);
  const [catalog, setCatalog] = useState([]);
  const [saved, setSaved] = useState({});
  const [selection, setSelection] = useState({});
  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [dialog, setDialog] = useState(null);

  const isEditable = canEdit && role && !role.protected;
  const isDirty = Boolean(isEditable) && !isSamePermissionSelection(selection, saved);

  const { requestLeave } = useLeaveGuard({ isDirty, fallback: "/links/roles", setDialog });

  useEffect(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;

    Promise.all([getRole(code, { roles }), listPermissions({}, { roles })])
      .then(([currentRole, { items }]) => {
        if (!isMounted) return;
        const known = new Set(items.map((item) => item.code));
        const current = toPermissionSelection(
          currentRole.permissions.filter((item) => known.has(item.code)),
        );
        setRole(currentRole);
        setCatalog(items);
        setSaved(current);
        setSelection(current);
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "FORBIDDEN") setLoadState("forbidden");
        else if (error?.code === "ROLE_NOT_FOUND") setLoadState("not-found");
        else setLoadState("error");
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, code, permissionsLoaded, reloadKey, roles]);

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  function toggle(permissionCode) {
    setSaveError(null);
    setSelection((current) => {
      if (permissionCode in current) {
        const { [permissionCode]: _removed, ...rest } = current;
        return rest;
      }
      return { ...current, [permissionCode]: UNRESTRICTED_SCOPE };
    });
  }

  function changeScope(permissionCode, scope) {
    setSaveError(null);
    setSelection((current) => ({ ...current, [permissionCode]: scope }));
  }

  async function handleSave() {
    setIsSaving(true);
    setSaveError(null);

    try {
      const result = await replaceRolePermissions(
        code,
        { permissions: toRolePermissionsInput(selection, catalog) },
        { roles },
      );
      const next = toPermissionSelection(result.permissions);
      setRole(result);
      setSaved(next);
      setSelection(next);
      setDialog(savedDialog());
    } catch (error) {
      switch (error?.code) {
        case "SESSION_ENDED":
          return;
        case "FORBIDDEN":
          setDialog(forbiddenDialog("as permissões do perfil"));
          return;
        // Não ocorre pela tela; se ocorrer, o perfil recarrega com o aviso do `admin`.
        case "ROLE_IS_PROTECTED":
          retryLoad();
          return;
        default:
          // Nada foi alterado; a seleção continua na tela (seção 5.2).
          setSaveError(rolePermissionsErrorMessage(error));
      }
    } finally {
      setIsSaving(false);
    }
  }

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="as permissões do perfil"
          onRetry={permissionsFailed ? reloadPermissions : retryLoad}
        />
      );
    }

    if ((permissionsLoaded && !canRead) || loadState === "forbidden") {
      return <LinkNoAccess access="o acesso às permissões do perfil" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: requestLeave }}
          description="Este perfil não existe mais. Volte à lista e tente de novo."
          icon="users"
          title="Perfil não encontrado"
        />
      );
    }

    if (!permissionsLoaded || loadState === "loading") return <LinkLoading entity="permissões" />;

    if (role.protected) {
      return <InlineAlert title={ADMIN_ROLE_NOTICE} tone={ALERT_TONES.INFO} />;
    }

    if (catalog.length === 0) {
      // PENDENTE nas Mensagens (seção 10): o texto do VINC 06.2.2 fala do perfil,
      // mas o estado é o do catálogo vazio.
      return (
        <StateCard
          description="Este perfil ainda não tem permissões para marcar."
          icon="lock"
          title="Nenhuma permissão disponível"
        />
      );
    }

    return (
      <>
        {saveError ? <InlineNotice message={saveError} tone={NOTICE_TONES.ERROR} /> : null}
        {groupPermissionsByModule(catalog).map((group) => (
          <PermissionGroup
            disabled={!canEdit || isSaving}
            key={group.key}
            label={group.label}
            onScopeChange={changeScope}
            onToggle={toggle}
            permissions={group.permissions}
            selection={selection}
          />
        ))}
        {canEdit ? (
          <SelectionActions
            isSaving={isSaving}
            onCancel={requestLeave}
            onSave={handleSave}
            saveDisabled={!isDirty}
          />
        ) : null}
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={requestLeave}
          subtitle="Marque o que este perfil pode fazer."
          title={role ? `Permissões — ${role.name}` : "Permissões do perfil"}
        />
        {renderContent()}
      </ScrollView>

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
});
