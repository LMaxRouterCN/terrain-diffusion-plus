package com.github.xandergos.terraindiffusionmc.platform;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * 模组内所有目录创建的统一入口, 替代直接调用 {@link Files#createDirectories(Path)}。
 *
 * <p>存在的理由是 Windows 的目录联接(junction)。玩家可能把模型目录或缓存目录做成
 * junction, 让多个游戏实例共享同一份大文件。备忘录甲案草案记录的行为差异: JDK17 的
 * {@code Files.createDirectories} 在目标已经是指向目录的 junction 时会抛
 * {@code FileAlreadyExistsException}, JDK21 起才对这种情况幂等。本模组 1.20.1 分支
 * 强制 Java 17 编译运行, 所以这个差异对玩家是真实可见的。</p>
 *
 * <p>守卫写法不依赖版本差异成立与否: 先用 {@link Files#isDirectory(Path, java.nio.file.LinkOption...)}
 * 判断(默认跟随链接, 存活 junction、真目录、不存在三种情况判定都正确), 已存在就跳过,
 * 不存在才创建。新旧 JDK 下行为一致, 存活 junction 不会被误删也不会抛异常。</p>
 *
 * <p>代价: 多一次目录属性读取的系统调用。这些调用点全部在模组初始化或一次性缓存
 * 写入路径上, 频率极低, 开销可忽略。</p>
 */
public final class Directories {
    private Directories() {
    }

    /**
     * 确保 {@code directory} 作为目录存在: 已存在(含指向目录的 junction 或符号链接)则
     * 直接返回, 不存在则连同父目录一并创建。
     *
     * @return 传入的路径本身, 便于链式使用
     * @throws IOException 目录无法创建或属性无法读取时抛出
     */
    public static Path createIfAbsent(Path directory) throws IOException {
        // isDirectory 默认跟随链接: junction 指向的目录存在即为 true, 悬空链接/不存在/普通文件为 false
        if (!Files.isDirectory(directory)) {
            Files.createDirectories(directory);
        }
        return directory;
    }
}