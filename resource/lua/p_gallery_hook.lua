-- p_gallery_hook.lua
-- 恢复 10 页 / 109 组 / 1,001 差分 H-CG 画廊与 2 页 / 17 场景 H 回想模式，
-- 并恢复画廊顶部「SCENE」标签页按钮。
-- 仅 Hook 原版 GalleryCgMenu / GallerySceneMenu / GalleryBgmMenu，不修改 menu_gallery.lua 本体。

local CG_FLAGS_109 = {
    1120, 1121, 1122, 1123, 1124, 1125, 1127, 1128, 1129, 1126,
    1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137, 1138, 1139,
    1140, 1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1151,
    1153, 1157, 1149, 1150, 1152, 1154, 1155, 1156, 1158, 1159,
    1160, 1161, 1162, 1163, 1164, 1165, 1166, 1167, 1168, 1169,
    1170, 1171, 1172, 1173, 1175, 1174, 1176, 1177, 1178, 1179,
    1180, 1181, 1182, 1183, 1184, 1185, 1186, 1187, 1188, 1189,
    1190, 1191, 1192, 1193, 1194, 1195, 1196, 1197, 1198, 1199,
    1200, 1201, 1202, 1203, 1204, 1205, 1206, 1209, 1210, 1207,
    1211, 1208, 1213, 1216, 1212, 1214, 1215, 1217, 1218, 1219,
    1220, 1225, 1221, 1223, 1222, 1224, 1226, 1227, 1228,
}

local REPLAY_FLAGS_17 = {
    1090, 1091, 1092, 1093, 1094, 1095, 1096, 1097, 1098, 1099,
    1100, 1101, 1102, 1103, 1104, 1105, 1106,
}

local _orig_GalleryCgMenu = GalleryCgMenu
local _orig_GallerySceneMenu = GallerySceneMenu
local _orig_GalleryBgmMenu = GalleryBgmMenu

function GalleryCgMenu(ptr)
    _orig_GalleryCgMenu(ptr)
    ptr.CgMenu.PageMax = 10

    ptr.CgButtonJob = function(self, btn, ev, a3, a4)
        if btn ~= 0 and ev == "LU" then
            local thMax = 201 + self.CgMenu.ThAllMax
            if 201 <= btn and btn <= thMax then
                local slot = btn - 200
                local retNo = self:GetCgRetNo(g_GalleryInfo.CgPage, slot)
                cfunc.LegacyGame__lua_SetVariable(99, 1)
                cfunc.LegacyGame__lua_SetVariable(105, retNo)
                self:closeGallery(0)
            elseif 101 <= btn and btn <= 115 then
                local page = btn - 100
                self:CGPageInit(page, false)
            end
        end
    end

    ptr.GetCgThumbnailOnOff = function(self, page, slot)
        local onIdx = (page - 1) * 30 - (slot - 1) + 13
        local offIdx = (page - 1) * 30 - (slot - 1) + 27
        if page == 10 then
            onIdx = 272 - (slot - 1)
            offIdx = 275 - (slot - 1)
        end
        local layOn = self.CgMenu.LayerName
        local layOff = self.CgMenu.LayerNameOff
        if self.CgMenu.ThFileNameOff == nil then
            layOff = self.CgMenu.LayerName
        end
        return onIdx, offIdx, layOn, layOff
    end

    ptr.GetCgFlag = function(self, page, slot)
        local idx = (page - 1) * self.CgMenu.ThAllMax + slot
        local fid = CG_FLAGS_109[idx]
        if fid == nil then
            return -1
        end
        if cfunc.LegacyGame__lua_GetFlag(fid) then
            return 1
        else
            return 0
        end
    end
end

function GallerySceneMenu(ptr)
    _orig_GallerySceneMenu(ptr)

    ptr.SceneButtonJob = function(self, btn, ev, a3, a4)
        if btn ~= 0 and ev == "LU" then
            local thMax = 201 + self.SceneMenu.ThAllMax
            if 201 <= btn and btn <= thMax then
                local slot = btn - 200
                cfunc.LegacyGame__lua_SetVariable(99, 2)
                cfunc.LegacyGame__lua_SetVariable(101, g_GalleryInfo.ScenePage)
                cfunc.LegacyGame__lua_SetVariable(110, slot)
                self:GalleryBgmStop()
                self:closeGallery(2)
                g_menuExecute = false
            elseif 101 <= btn and btn <= 115 then
                local page = btn - 100
                self:ScenePageInit(page, false)
            end
        end
    end

    ptr.GetSceneFlag = function(self, page, slot)
        local idx = (page - 1) * self.SceneMenu.ThAllMax + slot
        local fid = REPLAY_FLAGS_17[idx]
        if fid == nil then
            return -1
        end
        if cfunc.LegacyGame__lua_GetFlag(fid) then
            return 1
        else
            return 0
        end
    end
end

function GalleryBgmMenu(ptr)
    _orig_GalleryBgmMenu(ptr)

    local _orig_MenuButtonInit = ptr.MenuButtonInit
    ptr.MenuButtonInit = function(self, ...)
        if self.BT_DataBace ~= nil and self.BT_DataBace.Scene == nil then
            self:MenuButtonSet(
                self.BT_DataBace, "Scene", 1, "GalleryBace",
                20, 35, 25, 30, 40, 2, 0, 0
            )
            self.MenuButton:SetList("BT_DataBace", self.BT_DataBace)
        end
        return _orig_MenuButtonInit(self, ...)
    end

    local _orig_initPageGallery = ptr.initPageGallery
    ptr.initPageGallery = function(self, page, instant)
        local target = page
        if target == 0 then
            target = g_GalleryInfo.Page
        end
        _orig_initPageGallery(self, page, instant)
        if self.BT_DataBace ~= nil and self.BT_DataBace.Scene ~= nil then
            if target == 2 then
                self.BT_DataBace.Scene:bt_SetActive(1)
            else
                self.BT_DataBace.Scene:bt_SetActive(0)
            end
        end
    end
end
